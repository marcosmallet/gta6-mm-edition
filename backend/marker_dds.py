"""Marcadores R/G/B embutidos em DDS BC7 sintético + leitura de volta.

Fallback do backlog quando a tabela real das 11.171 peças não está
disponível: a grade 3×2 de ``backend/mask_flags.py`` (slot 4 apenas)
vira um DDS BC7 sRGB (DXGI 99) 1024×1024 com 9 mipmaps, gerado sem
encoder externo. Cada bloco 4×4 é um bloco BC7 modo 6 de cor constante
(endpoints iguais, índices zero), exato a ±1 por canal porque o p-bit
do endpoint é compartilhado entre canais. Fronteiras de patch são
quantizadas por bloco; a leitura de volta amostra os centros.

Este DDS **não** entra no M&M Pack v2: aquele pacote é amarrado por
hash ao M&M TEST 001 e exige alfa dentro da estampa (BOX), enquanto o
marcador é opaco de quadro inteiro. O pacote aqui é próprio
(manifest/audit/hashes), determinístico e claramente sintético.
Nada disto prova integração nativa: evidência D, ``native_ready=false``.
Alvo: PPSA38500, 01.002.002, FW 13.60, entrada 1019, controle 674.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import struct
import zipfile

from PIL import Image

from .mask_flags import MARKER_INTERPRETATION, MARKER_PATCHES, TARGET

SIZES = [1024 >> i for i in range(9)]
DDS_HEADER_BYTES = 148
TOLERANCE = 1
MIN_CHECKED_MIP = 64
PREFIX = "mm-marker-pack/"
FILES = ("manifest.json", "marker.dds", "audit.json", "hashes.json")


class MarkerDdsError(ValueError):
    """DDS/pacote de marcador inválido ou divergente."""


def _check(condition, message):
    if not condition:
        raise MarkerDdsError(message)


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def constant_bc7_block(rgba: tuple[int, int, int, int]) -> bytes:
    """Bloco BC7 modo 6 (1 subconjunto) de cor constante, índices zero.

    Layout (LSB primeiro, 128 bits): modo (7) + endpoints canal a canal
    R0 R1 G0 G1 B0 B1 A0 A1 (7 bits cada) + p0 p1 + índice âncora (3) +
    15 índices (4). Endpoint decodifica como ``(v << 1) | p``; com
    ``v = c >> 1`` o erro é no máximo 1 por canal.
    """
    _check(len(rgba) == 4 and all(0 <= c <= 255 for c in rgba),
           "Cor RGBA inválida.")
    best_p = min(
        (0, 1),
        key=lambda p: sum(abs(((c >> 1) << 1 | p) - c) for c in rgba),
    )
    fields = [(64, 7)]
    for channel in rgba:
        fields += [(channel >> 1, 7), (channel >> 1, 7)]
    fields += [(best_p, 1), (best_p, 1), (0, 3)] + [(0, 4)] * 15
    value = shift = 0
    for field, bits in fields:
        value |= (field & ((1 << bits) - 1)) << shift
        shift += bits
    _check(shift == 128, "Layout BC7 modo 6 deve somar 128 bits.")
    return value.to_bytes(16, "little")


def patch_at(x: int, y: int, size: int) -> tuple[str, tuple[int, int, int]]:
    col = min(x * 3 // size, 2)
    row = min(y * 2 // size, 1)
    return MARKER_PATCHES[row * 3 + col]


def _mip_blocks(size: int) -> bytes:
    blocks = bytearray()
    for by in range(size // 4):
        for bx in range(size // 4):
            _, (r, g, b) = patch_at(bx * 4 + 2, by * 4 + 2, size)
            blocks += constant_bc7_block((r, g, b, 255))
    return bytes(blocks)


def dds_header() -> bytes:
    """Mesmo cabeçalho de ``backend/dds_author.py`` (DX10, DXGI 99)."""
    legacy = [124, 0xA1007, 1024, 1024, 1024**2, 0, 9] + [0] * 11
    pixel_format = struct.pack("<II4s5I", 32, 4, b"DX10", 0, 0, 0, 0, 0)
    caps = [0x401008, 0, 0, 0, 0]
    dx10 = [99, 3, 0, 1, 1]
    return (b"DDS " + struct.pack("<18I", *legacy) + pixel_format
            + struct.pack("<10I", *caps, *dx10))


def build_marker_dds() -> bytes:
    return dds_header() + b"".join(_mip_blocks(size) for size in SIZES)


def split_mips(dds: bytes) -> dict[int, bytes]:
    expected = DDS_HEADER_BYTES + sum(size * size for size in SIZES)
    _check(len(dds) == expected and dds[:DDS_HEADER_BYTES] == dds_header(),
           "Cabeçalho ou tamanho do DDS de marcador inválido.")
    mips, offset = {}, DDS_HEADER_BYTES
    for size in SIZES:
        mips[size] = dds[offset:offset + size * size]
        offset += size * size
    return mips


def read_back(dds: bytes) -> dict:
    """Decodifica cada mip com o leitor BC7 do Pillow e amostra centros."""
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
        samples = []
        for index, (name, rgb) in enumerate(MARKER_PATCHES):
            col, row = index % 3, index // 3
            x = int((col + 0.5) * size / 3)
            y = int((row + 0.5) * size / 2)
            got = image.getpixel((x, y))
            error = max(abs(got[i] - rgb[i]) for i in range(3))
            samples.append({"patch": name, "expected": list(rgb),
                            "got": list(got), "max_error": error})
        levels.append({
            "size": size,
            "sha256": _digest(mips[size]),
            "checked": size >= MIN_CHECKED_MIP,
            "max_error": max(s["max_error"] for s in samples),
            "samples": samples,
        })
    checked = [level for level in levels if level["checked"]]
    return {
        "target": TARGET,
        "slot": 4,
        "editable_slot_only": True,
        "control_entry_untouched": 674,
        "dds_sha256": _digest(dds),
        "dds_bytes": len(dds),
        "levels": levels,
        "max_error_checked": max(level["max_error"] for level in checked),
        "tolerance": TOLERANCE,
        "readback_ok": all(level["max_error"] <= TOLERANCE
                           for level in checked),
        "interpretation": MARKER_INTERPRETATION,
        "evidence": "D",
        "native_ready": False,
        "note": ("Mips menores que 64 são informativos: um bloco 4×4 não "
                 "representa 6 patches. Read-back local não é integração."),
    }


def build_marker_pack() -> bytes:
    dds = build_marker_dds()
    audit = read_back(dds)
    _check(audit["readback_ok"], "Read-back do marcador falhou.")
    manifest = {
        "format": "mm-marker-pack/1",
        "synthetic": True,
        "target": TARGET,
        "slot": 4,
        "control_entry_untouched": 674,
        "dds_sha256": audit["dds_sha256"],
        "not_mm_pack_v2": ("Pack v2 é amarrado por hash ao M&M TEST 001 "
                           "e exige alfa na estampa; marcador é opaco."),
        "evidence": "D",
        "native_ready": False,
    }
    files = {
        "manifest.json": json.dumps(manifest, indent=2,
                                    sort_keys=True).encode(),
        "marker.dds": dds,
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


def validate_marker_pack(raw: bytes) -> dict:
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            _check(set(z.namelist()) == {PREFIX + name for name in FILES},
                   "Arquivos do pacote de marcador divergem.")
            files = {name: z.read(PREFIX + name) for name in FILES}
    except zipfile.BadZipFile as exc:
        raise MarkerDdsError("Pacote de marcador não é um ZIP válido.") from exc
    hashes = json.loads(files["hashes.json"])
    _check(all(hashes.get(name) == _digest(files[name])
               for name in FILES if name != "hashes.json"),
           "Hash divergente no pacote de marcador.")
    manifest = json.loads(files["manifest.json"])
    audit = read_back(files["marker.dds"])
    _check(manifest["dds_sha256"] == audit["dds_sha256"]
           and audit["readback_ok"],
           "Manifesto/read-back divergem do DDS empacotado.")
    return {"manifest": manifest, "audit": audit, "valid": True}


def to_markdown() -> str:
    audit = read_back(build_marker_dds())
    lines = [
        "# Marcadores R/G/B no DDS sintético — read-back", "",
        ("Alvo: PPSA38500 · 01.002.002 · FW 13.60 · entrada 1019 · "
         "controle 674 · arte sintética. Gerado por "
         "`backend/marker_dds.py`; evidência D, nenhum nível elevado."), "",
        (f"- DDS BC7 sRGB (DXGI 99) 1024×1024, 9 mipmaps, "
         f"{audit['dds_bytes']} bytes, SHA-256 `{audit['dds_sha256']}`."),
        ("- Blocos BC7 modo 6 de cor constante gerados sem encoder "
         "externo; erro máximo nos centros dos patches (mips ≥ 64): "
         f"{audit['max_error_checked']} (tolerância {TOLERANCE})."),
        ("- Grade 3×2 R/G/B/cinza128/branco/preto só no slot 4; "
         "controle 674 intacto; fronteiras quantizadas por bloco 4×4."),
        ("- Não entra no M&M Pack v2 (amarrado por hash ao TEST 001 e "
         "alfa na estampa); pacote próprio determinístico "
         "`mm-marker-pack/1` com manifest/audit/hashes."),
        ("- `readback_ok=true` prova só o artefato local; "
         "`native_ready=false`."),
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--markdown", action="store_true")
    args = parser.parse_args()
    print(to_markdown() if args.markdown else json.dumps(
        {k: v for k, v in read_back(build_marker_dds()).items()
         if k != "levels"}, indent=2))


if __name__ == "__main__":
    main()
