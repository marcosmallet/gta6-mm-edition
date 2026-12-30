"""Marcadores de orientação UV + classificador de transformação diedral.

Blocker 2 de ``docs/REMAINING_BLOCKERS.md`` pede testar marcadores de
orientação no UV: quando (e se) uma textura sintética aparecer numa
superfície, é preciso distinguir identidade de flip/rotação/transposição
sem depender de leitura visual subjetiva. Este módulo gera um DDS BC7
sRGB (DXGI 99) 1024×1024, 9 mipmaps, só para o slot 4, com quatro
cantos de cores únicas (TL vermelho, TR verde, BR branco, BL azul),
centro cinza128 e fundo preto — layout assimétrico sob todo o grupo
diedral D4 (8 transformações). O classificador recebe as cores
observadas nos quatro cantos (de uma imagem sintética hoje; de uma
captura recortada amanhã) e devolve a transformação, a margem para a
segunda melhor hipótese e um veredito que recusa classificar quando a
observação é ambígua ou incompatível — nunca eleva evidência sozinho.

Reaproveita os blocos BC7 de cor constante de ``backend/marker_dds.py``.
Não entra no M&M Pack v2 (amarrado por hash ao M&M TEST 001); pacote
próprio determinístico ``mm-orientation-pack/1``. Evidência D,
``native_ready=false``. Alvo: PPSA38500, 01.002.002, FW 13.60,
entrada 1019, controle 674 intacto, arte sintética.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import zipfile

from PIL import Image

from .marker_dds import SIZES, constant_bc7_block, dds_header, split_mips
from .mask_flags import TARGET

# Ordem canônica dos cantos: TL, TR, BR, BL (sentido horário).
CORNERS = ("tl", "tr", "br", "bl")
CORNER_COLORS = {
    "tl": (255, 0, 0),
    "tr": (0, 255, 0),
    "br": (255, 255, 255),
    "bl": (0, 0, 255),
}
CENTER_COLOR = (128, 128, 128)
BACKGROUND = (0, 0, 0)
CORNER_FRACTION = 0.25   # lado do quadrado de canto, fração do tamanho
CENTER_FRACTION = 0.25   # lado do quadrado central
TOLERANCE = 1
MIN_CHECKED_MIP = 64
# Distância máxima (euclidiana RGB) para aceitar um canto observado e
# margem mínima sobre a 2ª hipótese para o veredito ser conclusivo.
MAX_CORNER_DISTANCE = 90.0
MIN_MARGIN = 40.0
PREFIX = "mm-orientation-pack/"
FILES = ("manifest.json", "orientation.dds", "audit.json", "hashes.json")

# Transformação aplicada à imagem: destino (xd, yd) -> fonte (xs, ys),
# coordenadas normalizadas com origem no canto superior esquerdo.
_INVERSE = {
    "identity": lambda x, y: (x, y),
    "rot90_cw": lambda x, y: (y, 1 - x),
    "rot180": lambda x, y: (1 - x, 1 - y),
    "rot90_ccw": lambda x, y: (1 - y, x),
    "flip_left_right": lambda x, y: (1 - x, y),
    "flip_top_bottom": lambda x, y: (x, 1 - y),
    "transpose": lambda x, y: (y, x),
    "transverse": lambda x, y: (1 - y, 1 - x),
}
TRANSFORMS = tuple(_INVERSE)
_CORNER_XY = {"tl": (0, 0), "tr": (1, 0), "br": (1, 1), "bl": (0, 1)}
_XY_CORNER = {xy: name for name, xy in _CORNER_XY.items()}


class UvOrientationError(ValueError):
    """DDS/pacote/observação de orientação inválido ou divergente."""


def _check(condition, message):
    if not condition:
        raise UvOrientationError(message)


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def expected_corners(transform: str) -> dict[str, tuple[int, int, int]]:
    """Cor esperada em cada canto após aplicar ``transform`` à imagem."""
    _check(transform in _INVERSE, f"Transformação desconhecida: {transform}")
    inverse = _INVERSE[transform]
    return {
        corner: CORNER_COLORS[_XY_CORNER[inverse(*_CORNER_XY[corner])]]
        for corner in CORNERS
    }


def color_at(x: int, y: int, size: int) -> tuple[int, int, int]:
    """Cor sintética no pixel (x, y) de um nível quadrado ``size``."""
    _check(size > 0 and 0 <= x < size and 0 <= y < size,
           "Coordenada fora do nível.")
    fx, fy = (x + 0.5) / size, (y + 0.5) / size
    edge = CORNER_FRACTION
    if fx < edge and fy < edge:
        return CORNER_COLORS["tl"]
    if fx >= 1 - edge and fy < edge:
        return CORNER_COLORS["tr"]
    if fx >= 1 - edge and fy >= 1 - edge:
        return CORNER_COLORS["br"]
    if fx < edge and fy >= 1 - edge:
        return CORNER_COLORS["bl"]
    half = CENTER_FRACTION / 2
    if abs(fx - 0.5) < half and abs(fy - 0.5) < half:
        return CENTER_COLOR
    return BACKGROUND


def synthetic_image(size: int = 1024) -> Image.Image:
    """Imagem RGBA do marcador, gerada por blocos de cor constante."""
    _check(size >= 16 and size % 4 == 0, "Tamanho deve ser múltiplo de 4 ≥ 16.")
    image = Image.new("RGBA", (size, size), (*BACKGROUND, 255))
    edge = int(size * CORNER_FRACTION)
    half = int(size * CENTER_FRACTION) // 2
    boxes = {
        "tl": (0, 0, edge, edge),
        "tr": (size - edge, 0, size, edge),
        "br": (size - edge, size - edge, size, size),
        "bl": (0, size - edge, edge, size),
    }
    for corner, box in boxes.items():
        image.paste((*CORNER_COLORS[corner], 255), box)
    image.paste((*CENTER_COLOR, 255),
                (size // 2 - half, size // 2 - half,
                 size // 2 + half, size // 2 + half))
    return image


def _mip_blocks(size: int) -> bytes:
    blocks = bytearray()
    for by in range(size // 4):
        for bx in range(size // 4):
            rgb = color_at(bx * 4 + 2, by * 4 + 2, size)
            blocks += constant_bc7_block((*rgb, 255))
    return bytes(blocks)


def build_orientation_dds() -> bytes:
    return dds_header() + b"".join(_mip_blocks(size) for size in SIZES)


def _corner_sample_points(size: int) -> dict[str, tuple[int, int]]:
    inset = max(1, int(size * CORNER_FRACTION / 2))
    return {
        "tl": (inset, inset),
        "tr": (size - 1 - inset, inset),
        "br": (size - 1 - inset, size - 1 - inset),
        "bl": (inset, size - 1 - inset),
    }


def sample_corners(image: Image.Image) -> dict[str, tuple[int, int, int]]:
    """Amostra o centro de cada quadrado de canto de uma imagem quadrada."""
    _check(image.width == image.height and image.width >= 16,
           "Imagem de observação deve ser quadrada ≥ 16×16.")
    rgb = image.convert("RGB")
    return {corner: rgb.getpixel(xy)
            for corner, xy in _corner_sample_points(rgb.width).items()}


def _distance(a, b) -> float:
    return math.sqrt(sum((int(a[i]) - int(b[i])) ** 2 for i in range(3)))


def classify(observed: dict) -> dict:
    """Classifica cantos observados numa das 8 transformações diedrais.

    Vereditos: ``classified`` (margem e distâncias dentro dos limites),
    ``ambiguous`` (duas hipóteses perto demais) ou ``incompatible``
    (algum canto longe de qualquer cor esperada — ex.: tint/paleta
    alterando as cores, caso em que nada é concluído).
    """
    _check(set(observed) == set(CORNERS),
           "Observação deve ter exatamente tl/tr/br/bl.")
    for corner, rgb in observed.items():
        _check(len(rgb) == 3 and all(0 <= int(c) <= 255 for c in rgb),
               f"Cor observada inválida em {corner}.")
    scored = []
    for transform in TRANSFORMS:
        expected = expected_corners(transform)
        distances = {c: _distance(observed[c], expected[c]) for c in CORNERS}
        scored.append((sum(distances.values()), transform, distances))
    scored.sort(key=lambda item: (item[0], item[1]))
    (best_total, best, best_distances), (second_total, second, _) = \
        scored[0], scored[1]
    margin = second_total - best_total
    worst = max(best_distances.values())
    if worst > MAX_CORNER_DISTANCE:
        verdict = "incompatible"
    elif margin < MIN_MARGIN:
        verdict = "ambiguous"
    else:
        verdict = "classified"
    return {
        "verdict": verdict,
        "transform": best if verdict == "classified" else None,
        "best_hypothesis": best,
        "second_hypothesis": second,
        "margin": round(margin, 2),
        "worst_corner_distance": round(worst, 2),
        "corner_distances": {c: round(d, 2)
                             for c, d in best_distances.items()},
        "evidence": "D",
        "native_ready": False,
        "note": ("Classificação local de arte sintética; um veredito "
                 "classified numa captura futura ainda exigiria fonte "
                 "registrada antes de promover qualquer elo."),
    }


def classify_image(image: Image.Image) -> dict:
    result = classify(sample_corners(image))
    result["observed_corners"] = {
        c: list(rgb) for c, rgb in sample_corners(image).items()}
    return result


def read_back(dds: bytes) -> dict:
    """Decodifica cada mip (Pillow BC7) e classifica os cantos amostrados."""
    mips = split_mips(dds)
    with Image.open(io.BytesIO(dds), formats=["DDS"]) as main:
        main.load()
        _check(main.mode == "RGBA" and main.size == (1024, 1024),
               "Leitura DDS independente falhou.")
        pillow_mip0 = main.tobytes()
    levels = []
    for size in SIZES:
        image = Image.frombytes("RGBA", (size, size), mips[size],
                                "bcn", 7, "BC7")
        if size == 1024:
            _check(image.tobytes() == pillow_mip0,
                   "Mip 0 diverge entre decodificadores.")
        checked = size >= MIN_CHECKED_MIP
        entry = {"size": size, "sha256": _digest(mips[size]),
                 "checked": checked}
        if checked:
            result = classify_image(image)
            entry["classification"] = result
            entry["max_error"] = max(
                abs(result["observed_corners"][c][i] - CORNER_COLORS[c][i])
                for c in CORNERS for i in range(3))
        levels.append(entry)
    checked_levels = [level for level in levels if level["checked"]]
    return {
        "target": TARGET,
        "slot": 4,
        "editable_slot_only": True,
        "control_entry_untouched": 674,
        "dds_sha256": _digest(dds),
        "dds_bytes": len(dds),
        "levels": levels,
        "max_error_checked": max(l["max_error"] for l in checked_levels),
        "tolerance": TOLERANCE,
        "readback_ok": all(
            l["max_error"] <= TOLERANCE
            and l["classification"]["verdict"] == "classified"
            and l["classification"]["transform"] == "identity"
            for l in checked_levels),
        "evidence": "D",
        "native_ready": False,
        "note": ("Mips menores que 64 são informativos. Read-back local "
                 "não é integração nem prova de orientação no jogo."),
    }


def build_orientation_pack() -> bytes:
    dds = build_orientation_dds()
    audit = read_back(dds)
    _check(audit["readback_ok"], "Read-back de orientação falhou.")
    manifest = {
        "format": "mm-orientation-pack/1",
        "synthetic": True,
        "target": TARGET,
        "slot": 4,
        "control_entry_untouched": 674,
        "dds_sha256": audit["dds_sha256"],
        "corner_colors": {c: list(rgb) for c, rgb in CORNER_COLORS.items()},
        "not_mm_pack_v2": ("Pack v2 é amarrado por hash ao M&M TEST 001 "
                           "e exige alfa na estampa; marcador é opaco."),
        "evidence": "D",
        "native_ready": False,
    }
    files = {
        "manifest.json": json.dumps(manifest, indent=2,
                                    sort_keys=True).encode(),
        "orientation.dds": dds,
        "audit.json": json.dumps(audit, indent=2, sort_keys=True).encode(),
    }
    files["hashes.json"] = json.dumps(
        {name: _digest(data) for name, data in files.items()},
        indent=2, sort_keys=True).encode()
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_STORED) as z:
        for name in sorted(files):
            item = zipfile.ZipInfo(PREFIX + name, (1980, 1, 1, 0, 0, 0))
            item.create_system = 3
            item.external_attr = 0o100600 << 16
            z.writestr(item, files[name])
    return stream.getvalue()


def validate_orientation_pack(raw: bytes) -> dict:
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            _check(set(z.namelist()) == {PREFIX + name for name in FILES},
                   "Arquivos do pacote de orientação divergem.")
            files = {name: z.read(PREFIX + name) for name in FILES}
    except zipfile.BadZipFile as exc:
        raise UvOrientationError("Pacote não é um ZIP válido.") from exc
    hashes = json.loads(files["hashes.json"])
    _check(all(hashes.get(name) == _digest(files[name])
               for name in FILES if name != "hashes.json"),
           "Hash divergente no pacote de orientação.")
    manifest = json.loads(files["manifest.json"])
    audit = read_back(files["orientation.dds"])
    _check(manifest["dds_sha256"] == audit["dds_sha256"]
           and audit["readback_ok"],
           "Manifesto/read-back divergem do DDS empacotado.")
    return {"manifest": manifest, "audit": audit, "valid": True}


def to_markdown() -> str:
    audit = read_back(build_orientation_dds())
    corners = ", ".join(
        f"{c.upper()} {CORNER_COLORS[c]}" for c in CORNERS)
    lines = [
        "# Marcadores de orientação UV — DDS sintético + classificador", "",
        ("Alvo: PPSA38500 · 01.002.002 · FW 13.60 · entrada 1019 · "
         "controle 674 · arte sintética. Gerado por "
         "`backend/uv_orientation.py`; evidência D, nenhum nível elevado."),
        "",
        (f"- Cantos únicos ({corners}), centro cinza128, fundo preto, só "
         "no slot 4: layout assimétrico sob as 8 transformações diedrais "
         "(identidade, rotações de 90/180/270°, flips e transposições)."),
        (f"- DDS BC7 sRGB (DXGI 99) 1024×1024, 9 mipmaps, "
         f"{audit['dds_bytes']} bytes, SHA-256 `{audit['dds_sha256']}`; "
         f"erro máximo nos cantos (mips ≥ 64): "
         f"{audit['max_error_checked']} (tolerância {TOLERANCE})."),
        ("- Classificador recusa concluir: `incompatible` se algum canto "
         f"estiver a mais de {MAX_CORNER_DISTANCE:.0f} (euclidiana RGB) da "
         "cor esperada — ex.: tint/paleta alterando as cores — e "
         f"`ambiguous` se a margem para a 2ª hipótese for < {MIN_MARGIN:.0f}."),
        ("- Não entra no M&M Pack v2; pacote próprio determinístico "
         "`mm-orientation-pack/1` com manifest/audit/hashes."),
        ("- `readback_ok=true` e classificação `identity` provam só o "
         "artefato local; `native_ready=false`, orientação no jogo "
         "continua desconhecida (F)."),
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--markdown", action="store_true")
    args = parser.parse_args()
    print(to_markdown() if args.markdown else json.dumps(
        {k: v for k, v in read_back(build_orientation_dds()).items()
         if k != "levels"}, indent=2))


if __name__ == "__main__":
    main()
