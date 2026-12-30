"""Marcador e classificador do canal alfa do slot 4.

A semântica do alfa da entrada 1019 segue desconhecida (F): a arte do
Pack v2 carrega alfa próprio dentro da estampa, mas nada prova se o
material o ignora, mistura (blend), recorta (cutout) ou o trata como
pré-multiplicado. Cada resposta muda a preparação da arte (fundo sob
transparência, franjas, cobertura a distância), então este módulo
fecha a ferramenta de falsificação: um marcador sintético 6×2
(magenta/ciano × alfa 0/51/102/153/204/255, só slot 4) em DDS BC7
sRGB com read-back, e um classificador da cor observada dos 12
patches entre 7 hipóteses (todas E, nenhuma elevada aqui):

- ``alpha_ignored``: RGB passa sempre, mesmo com alfa 0.
- ``alpha_blend_srgb``: mistura alfa direto em espaço sRGB.
- ``alpha_blend_linear``: mistura em luz linear (EOTF sRGB exata).
- ``alpha_premultiplied``: RGB gravado pré-multiplicado tratado como
  direto e misturado (peso efetivo alfa²).
- ``alpha_cutout_half``: visível só com alfa ≥ 128.
- ``alpha_cutout_any``: visível com qualquer alfa > 0.
- ``alpha_inverted_blend``: peso 1 − alfa (alfa invertido no shader).

A observação carrega sombreamento escalar e cor de base desconhecidos
(o tecido sob a estampa): ambos são ajustados por mínimos quadrados
para cada hipótese antes de comparar (RMSE em 0–255). Com base
branca típica e sombreamento 0,8, a verdade sintética se separa da
segunda hipótese por RMSE ≥ 15 em todas as 7 — sem família
inseparável como a direta/tint dos canais RGB. Recusas:
``ambiguous`` (margem RMSE < 6) e ``incompatible`` (RMSE > 20).

Evidência da ferramenta: D (local, sintética). ``native_ready=false``;
classificar uma observação não eleva hipótese sem a fonte registrada.
Alvo: PPSA38500, 01.002.002, FW 13.60, entrada 1019, controle 674
intacto, arte sintética. O DDS não entra no M&M Pack v2.
"""

from __future__ import annotations

import argparse
import io
import json
import math

from PIL import Image

from .marker_dds import SIZES, constant_bc7_block, dds_header, split_mips
from .mask_flags import TARGET

ALPHAS = (0, 51, 102, 153, 204, 255)
ROWS = (("magenta", (255, 0, 255)), ("cyan", (0, 255, 255)))
PATCHES = tuple(
    (f"{row}_a{alpha}", rgb, alpha)
    for row, rgb in ROWS for alpha in ALPHAS
)
PATCH_NAMES = tuple(name for name, _, _ in PATCHES)
MAX_RMSE = 20.0  # acima disto, nenhuma hipótese explica a observação
MIN_MARGIN = 6.0  # margem RMSE mínima para classificar
MIN_CHECKED_MIP = 64
TOLERANCE = 1


class AlphaObservationError(ValueError):
    """Observação ou marcador de alfa inválido."""


def _check(condition, message):
    if not condition:
        raise AlphaObservationError(message)


def _weights(hypothesis: str, alpha: int) -> tuple[float, float]:
    """(peso do RGB do patch, peso da base) antes do sombreamento."""
    x = alpha / 255
    table = {
        "alpha_ignored": (1.0, 0.0),
        "alpha_blend_srgb": (x, 1 - x),
        "alpha_premultiplied": (x * x, 1 - x),
        "alpha_cutout_half": (1.0, 0.0) if alpha >= 128 else (0.0, 1.0),
        "alpha_cutout_any": (1.0, 0.0) if alpha > 0 else (0.0, 1.0),
        "alpha_inverted_blend": (1 - x, x),
    }
    _check(hypothesis in table, f"Hipótese desconhecida: {hypothesis}")
    return table[hypothesis]


HYPOTHESES = (
    "alpha_ignored", "alpha_blend_srgb", "alpha_blend_linear",
    "alpha_premultiplied", "alpha_cutout_half", "alpha_cutout_any",
    "alpha_inverted_blend",
)


def _srgb_decode(value: float) -> float:
    v = value / 255
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def _srgb_encode(linear: float) -> float:
    v = (12.92 * linear if linear <= 0.0031308
         else 1.055 * linear ** (1 / 2.4) - 0.055)
    return 255 * v


def simulate(hypothesis: str, base=(225, 228, 230),
             shading: float = 0.8) -> dict[str, list[float]]:
    """Cor observada sintética dos 12 patches sob uma hipótese."""
    _check(hypothesis in HYPOTHESES, f"Hipótese desconhecida: {hypothesis}")
    observed = {}
    for name, rgb, alpha in PATCHES:
        if hypothesis == "alpha_blend_linear":
            x = alpha / 255
            observed[name] = [
                shading * _srgb_encode(
                    x * _srgb_decode(c) + (1 - x) * _srgb_decode(b))
                for c, b in zip(rgb, base, strict=True)
            ]
        else:
            p, q = _weights(hypothesis, alpha)
            observed[name] = [shading * (p * c + q * b)
                              for c, b in zip(rgb, base, strict=True)]
    return observed


def _solve(matrix, vector) -> list[float]:
    """Eliminação gaussiana com pivô parcial (sistema pequeno)."""
    n = len(vector)
    rows = [list(matrix[i]) + [vector[i]] for i in range(n)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(rows[r][col]))
        rows[col], rows[pivot] = rows[pivot], rows[col]
        divisor = rows[col][col] or 1e-12
        rows[col] = [v / divisor for v in rows[col]]
        for r in range(n):
            if r != col and rows[r][col]:
                factor = rows[r][col]
                rows[r] = [v - factor * w
                           for v, w in zip(rows[r], rows[col], strict=True)]
    return [rows[i][n] for i in range(n)]


def _fit_linear(hypothesis, observed) -> tuple[float, dict]:
    """Ajusta sombreamento u e base sombreada v: obs = u·p·C + q·v."""
    matrix = [[0.0] * 4 for _ in range(4)]
    vector = [0.0] * 4
    for name, rgb, alpha in PATCHES:
        p, q = _weights(hypothesis, alpha)
        for channel in range(3):
            row = [0.0] * 4
            row[0] = p * rgb[channel]
            row[1 + channel] = q
            for i in range(4):
                vector[i] += row[i] * observed[name][channel]
                for j in range(4):
                    matrix[i][j] += row[i] * row[j]
    for i in range(4):  # regulariza direções sem sinal (ex.: q=0)
        matrix[i][i] += 1e-9
    u, *v = _solve(matrix, vector)
    squared = 0.0
    for name, rgb, alpha in PATCHES:
        p, q = _weights(hypothesis, alpha)
        for channel in range(3):
            predicted = u * p * rgb[channel] + q * v[channel]
            squared += (predicted - observed[name][channel]) ** 2
    rmse = math.sqrt(squared / (3 * len(PATCHES)))
    base = [round(v[c] / u, 1) if u else None for c in range(3)]
    return rmse, {"shading": round(u, 4), "fitted_base": base}


def _fit_blend_linear(observed) -> tuple[float, dict]:
    """Ajusta sombreamento e base por alternância (modelo não linear)."""
    base = [225.0, 228.0, 230.0]
    shading = 0.8
    for _ in range(30):
        # Sombreamento ótimo para a base atual (mínimos quadrados 1D).
        numerator = denominator = 0.0
        for name, rgb, alpha in PATCHES:
            x = alpha / 255
            for channel in range(3):
                unit = _srgb_encode(
                    x * _srgb_decode(rgb[channel])
                    + (1 - x) * _srgb_decode(base[channel]))
                numerator += unit * observed[name][channel]
                denominator += unit * unit
        shading = numerator / denominator if denominator else 0.0
        # Base ótima por canal (busca áurea em 0–255, erro separável).
        for channel in range(3):
            def error(candidate, channel=channel, shading=shading):
                total = 0.0
                for name, rgb, alpha in PATCHES:
                    x = alpha / 255
                    predicted = shading * _srgb_encode(
                        x * _srgb_decode(rgb[channel])
                        + (1 - x) * _srgb_decode(candidate))
                    total += (predicted - observed[name][channel]) ** 2
                return total
            lo, hi = 0.0, 255.0
            for _ in range(60):
                mid1 = lo + (hi - lo) * 0.382
                mid2 = lo + (hi - lo) * 0.618
                if error(mid1) < error(mid2):
                    hi = mid2
                else:
                    lo = mid1
            base[channel] = (lo + hi) / 2
    squared = 0.0
    for name, rgb, alpha in PATCHES:
        x = alpha / 255
        for channel in range(3):
            predicted = shading * _srgb_encode(
                x * _srgb_decode(rgb[channel])
                + (1 - x) * _srgb_decode(base[channel]))
            squared += (predicted - observed[name][channel]) ** 2
    rmse = math.sqrt(squared / (3 * len(PATCHES)))
    return rmse, {"shading": round(shading, 4),
                  "fitted_base": [round(b, 1) for b in base]}


def _validate_observed(observed) -> dict[str, tuple[float, ...]]:
    _check(isinstance(observed, dict), "Observação deve ser um objeto.")
    _check(set(observed) == set(PATCH_NAMES),
           f"Observação deve ter exatamente os patches {PATCH_NAMES}.")
    clean = {}
    for name in PATCH_NAMES:
        rgb = observed[name]
        _check(isinstance(rgb, (list, tuple)) and len(rgb) == 3
               and all(isinstance(c, (int, float))
                       and not isinstance(c, bool) and 0 <= c <= 255
                       for c in rgb),
               f"Patch {name}: esperado [R, G, B] em 0–255.")
        clean[name] = tuple(float(c) for c in rgb)
    return clean


def classify(observed) -> dict:
    """Classifica a semântica do alfa ou recusa concluir."""
    clean = _validate_observed(observed)
    scores = {}
    fits = {}
    for hypothesis in HYPOTHESES:
        if hypothesis == "alpha_blend_linear":
            scores[hypothesis], fits[hypothesis] = _fit_blend_linear(clean)
        else:
            scores[hypothesis], fits[hypothesis] = _fit_linear(
                hypothesis, clean)
    ranking = sorted(scores.items(), key=lambda item: item[1])
    best, best_rmse = ranking[0]
    margin = ranking[1][1] - best_rmse
    if best_rmse > MAX_RMSE:
        verdict, hypothesis = "incompatible", None
        candidates: list[str] = []
    elif margin < MIN_MARGIN:
        verdict, hypothesis = "ambiguous", None
        candidates = [name for name, rmse in ranking
                      if rmse - best_rmse < MIN_MARGIN]
    else:
        verdict, hypothesis = "classified", best
        candidates = [best]
    return {
        "target": TARGET,
        "slot": 4,
        "verdict": verdict,
        "hypothesis": hypothesis,
        "candidates": candidates,
        "rmse": {name: round(rmse, 3) for name, rmse in ranking},
        "margin": round(margin, 3),
        "fit": fits[best],
        "evidence": "D",
        "native_ready": False,
        "note": ("Hipóteses seguem E: classificar não eleva evidência "
                 "sem a fonte registrada da observação."),
    }


def separability(base=(225, 228, 230), shading: float = 0.8) -> dict:
    """Margem RMSE verdade × segunda hipótese, por hipótese simulada."""
    result = {}
    for hypothesis in HYPOTHESES:
        verdict = classify(simulate(hypothesis, base, shading))
        result[hypothesis] = {
            "verdict": verdict["verdict"],
            "classified_as": verdict["hypothesis"],
            "margin": verdict["margin"],
        }
    return result


def _patch_at(x: int, y: int, size: int) -> tuple[str, tuple, int]:
    col = min(x * 6 // size, 5)
    row = min(y * 2 // size, 1)
    return PATCHES[row * 6 + col]


def build_alpha_dds() -> bytes:
    """DDS BC7 sRGB 1024×1024, 9 mipmaps, marcador de alfa no slot 4."""
    payload = bytearray()
    for size in SIZES:
        for by in range(size // 4):
            for bx in range(size // 4):
                _, rgb, alpha = _patch_at(bx * 4 + 2, by * 4 + 2, size)
                payload += constant_bc7_block((*rgb, alpha))
    return dds_header() + bytes(payload)


def read_back(dds: bytes) -> dict:
    """Decodifica cada mip (Pillow BC7) e amostra os centros RGBA."""
    try:
        mips = split_mips(dds)
    except ValueError as exc:
        raise AlphaObservationError(str(exc)) from exc
    with Image.open(io.BytesIO(dds), formats=["DDS"]) as main:
        main.load()
        _check(main.mode == "RGBA" and main.size == (1024, 1024),
               "Leitura DDS independente falhou.")
    levels = []
    for size in SIZES:
        image = Image.frombytes("RGBA", (size, size), mips[size],
                                "bcn", 7, "BC7")
        samples = []
        for index, (name, rgb, alpha) in enumerate(PATCHES):
            col, row = index % 6, index // 6
            x = int((col + 0.5) * size / 6)
            y = int((row + 0.5) * size / 2)
            got = image.getpixel((x, y))
            error = max(abs(got[i] - (*rgb, alpha)[i]) for i in range(4))
            samples.append({"patch": name, "expected": [*rgb, alpha],
                            "got": list(got), "max_error": error})
        levels.append({
            "size": size,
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
        "dds_bytes": len(dds),
        "levels": levels,
        "max_error_checked": max(level["max_error"] for level in checked),
        "tolerance": TOLERANCE,
        "readback_ok": all(level["max_error"] <= TOLERANCE
                           for level in checked),
        "evidence": "D",
        "native_ready": False,
        "note": ("Mips menores que 64 são informativos. Read-back local "
                 "não é integração; o DDS não entra no M&M Pack v2."),
    }


def to_markdown() -> str:
    audit = read_back(build_alpha_dds())
    margins = separability()
    lines = [
        "# Marcador e classificador do canal alfa (slot 4)", "",
        ("Evidência D (ferramenta local, arte sintética). A semântica "
         "do alfa da entrada 1019 segue F; as 7 hipóteses abaixo são E "
         "e nenhuma é elevada por este documento. `native_ready=false`; "
         "alvo PPSA38500, 01.002.002, FW 13.60, entrada 1019, controle "
         "674 intacto."), "",
        (f"- Marcador 6×2 magenta/ciano × alfa 0/51/102/153/204/255 só "
         f"no slot 4, em DDS BC7 sRGB 1024×1024 com 9 mipmaps "
         f"({audit['dds_bytes']} bytes); read-back RGBA nos centros "
         f"(mips ≥ 64) com erro máximo {audit['max_error_checked']} "
         f"(tolerância {TOLERANCE}). Não entra no M&M Pack v2."),
        ("- O classificador ajusta sombreamento e cor de base por "
         "mínimos quadrados em cada hipótese e recusa concluir: "
         "`ambiguous` se a margem RMSE < 6, `incompatible` se o melhor "
         "RMSE > 20."),
        "",
        "## Separabilidade sintética (base 225/228/230, sombreamento 0,8)",
        "",
        "| Hipótese simulada | Veredito | Margem RMSE p/ 2ª |",
        "|---|---|---|",
    ]
    for hypothesis, row in margins.items():
        lines.append(f"| `{hypothesis}` | {row['verdict']} | "
                     f"{row['margin']} |")
    lines += [
        "",
        ("Sem família inseparável: a menor margem passa de 15 RMSE, "
         "contra ≈2,4–2,7 da família direta/tint dos canais RGB. Uma "
         "observação autorizada dos 12 patches decide a semântica do "
         "alfa — e, com ela, se a arte precisa de fundo sob a "
         "transparência, de alfa binário ou de pré-multiplicação. "
         "Até lá, hipóteses seguem E e a integração nativa ainda não implementada."),
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--markdown", action="store_true",
                        help="imprime docs/ALPHA_OBSERVATION.md")
    args = parser.parse_args()
    if args.markdown:
        print(to_markdown(), end="")
    else:
        print(json.dumps(separability(), indent=2))


if __name__ == "__main__":
    main()
