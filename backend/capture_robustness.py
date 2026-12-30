"""Robustez de captura do marcador de orientação UV.

O classificador cru de ``backend/uv_orientation.py`` compara distâncias
RGB absolutas (limite 90 por canto). Medido localmente neste ciclo:
uma captura perfeita apenas escurecida por exposição 0,55 já é
``incompatible`` nas 8 transformações diedrais — o canto branco cai
para ~140 e fica a ~199 de distância do branco esperado — embora a
identidade cromática de cada canto esteja intacta. Os patches do
slot 4 já têm calibração fotométrica (ciclo 02:53); os cantos de
orientação não tinham equivalente.

Este módulo adiciona duas defesas locais, sem elevar evidência:

- ``classify_chromaticity``: classifica pela cromaticidade
  ``(r, g, b) / (r+g+b)`` de cada canto, invariante a exposição e a
  gamma puros. Portões: canto escuro demais (soma < 30: cromaticidade
  instável sob ruído) e distância/margem mínimas. Limite honesto:
  cromaticidade apaga intensidade — sob hipótese monocromática todos
  os cantos viram cinza (1/3, 1/3, 1/3) e o veredito é
  ``incompatible``, nunca uma orientação inventada a partir de
  luminância. Também não distingue tint: é só orientação.
- ``sample_corners_median``: mediana por canal sobre a metade central
  de cada quadrado de canto, em vez do pixel único de
  ``uv_orientation.sample_corners`` — ruído de captura (σ=40) leva o
  pixel único a ~52–65 de distância do canto esperado, perto do
  limite cru de 90; a mediana de centenas de pixels fica a poucos
  níveis.

``degradation_report`` roda o arnês sintético (8 transformações ×
cenários de degradação) e resume vereditos. Evidência da ferramenta:
D (local, sintética); ``native_ready=false``. Alvo: PPSA38500,
01.002.002, FW 13.60, entrada 1019, controle 674 intacto, arte
sintética.
"""

from __future__ import annotations

import argparse
import io
import json
import math
import random
import statistics

from PIL import Image, ImageFilter

from . import uv_orientation

MAX_CHROMA_DISTANCE = 0.35   # pior canto, em unidades de cromaticidade
MIN_CHROMA_MARGIN = 0.25     # soma das distâncias: 2ª hipótese - melhor
MIN_CORNER_SUM = 30.0        # r+g+b mínimo p/ cromaticidade estável

# Transformação diedral -> operação PIL equivalente sobre a imagem.
_PIL_TRANSPOSE = {
    "identity": None,
    "rot90_cw": Image.ROTATE_270,
    "rot180": Image.ROTATE_180,
    "rot90_ccw": Image.ROTATE_90,
    "flip_left_right": Image.FLIP_LEFT_RIGHT,
    "flip_top_bottom": Image.FLIP_TOP_BOTTOM,
    "transpose": Image.TRANSPOSE,
    "transverse": Image.TRANSVERSE,
}


class CaptureRobustnessError(ValueError):
    """Observação inválida para classificação por cromaticidade."""


def _check(condition, message):
    if not condition:
        raise CaptureRobustnessError(message)


def chromaticity(rgb) -> tuple[float, float, float]:
    """Cromaticidade (r, g, b)/(r+g+b); preto puro vira (0, 0, 0)."""
    total = float(sum(rgb))
    if total <= 0:
        return (0.0, 0.0, 0.0)
    return tuple(float(c) / total for c in rgb)


def classify_chromaticity(observed: dict) -> dict:
    """Classifica cantos pela cromaticidade (invariante a exposição).

    Mesmo formato de veredito de ``uv_orientation.classify``, com
    ``mode="chromaticity"``. ``incompatible`` cobre canto escuro
    demais, canto longe de qualquer cor esperada (incl. observação
    monocromática) e é o veredito seguro quando a captura não sustenta
    a leitura; ``ambiguous`` quando duas hipóteses ficam perto demais.
    """
    _check(set(observed) == set(uv_orientation.CORNERS),
           "Observação deve ter exatamente tl/tr/br/bl.")
    for corner, rgb in observed.items():
        _check(len(rgb) == 3 and all(0 <= float(c) <= 255 for c in rgb),
               f"Cor observada inválida em {corner}.")
    darkest = min(sum(float(c) for c in observed[corner])
                  for corner in uv_orientation.CORNERS)
    scored = []
    for transform in uv_orientation.TRANSFORMS:
        expected = uv_orientation.expected_corners(transform)
        distances = {
            c: math.dist(chromaticity(observed[c]),
                         chromaticity(expected[c]))
            for c in uv_orientation.CORNERS
        }
        scored.append((sum(distances.values()), transform, distances))
    scored.sort(key=lambda item: (item[0], item[1]))
    (best_total, best, best_distances), (second_total, second, _) = \
        scored[0], scored[1]
    margin = second_total - best_total
    worst = max(best_distances.values())
    if darkest < MIN_CORNER_SUM or worst > MAX_CHROMA_DISTANCE:
        verdict = "incompatible"
    elif margin < MIN_CHROMA_MARGIN:
        verdict = "ambiguous"
    else:
        verdict = "classified"
    return {
        "verdict": verdict,
        "transform": best if verdict == "classified" else None,
        "best_hypothesis": best,
        "second_hypothesis": second,
        "margin": round(margin, 4),
        "worst_corner_distance": round(worst, 4),
        "corner_distances": {c: round(d, 4)
                             for c, d in best_distances.items()},
        "darkest_corner_sum": round(darkest, 1),
        "mode": "chromaticity",
        "evidence": "D",
        "native_ready": False,
        "note": ("Cromaticidade apaga intensidade e tint: só orienta. "
                 "Observação monocromática é incompatible, nunca "
                 "classificada por luminância."),
    }


def sample_corners_median(image: Image.Image) -> dict:
    """Mediana por canal da metade central de cada quadrado de canto."""
    _check(image.width == image.height and image.width >= 16,
           "Imagem de observação deve ser quadrada ≥ 16×16.")
    rgb = image.convert("RGB")
    size = rgb.width
    edge = int(size * uv_orientation.CORNER_FRACTION)
    inset = max(1, edge // 4)
    boxes = {
        "tl": (inset, inset, edge - inset, edge - inset),
        "tr": (size - edge + inset, inset, size - inset, edge - inset),
        "br": (size - edge + inset, size - edge + inset,
               size - inset, size - inset),
        "bl": (inset, size - edge + inset, edge - inset, size - inset),
    }
    sampled = {}
    for corner, box in boxes.items():
        region = rgb.crop(box)
        raw = region.tobytes()
        pixels = [tuple(raw[i:i + 3]) for i in range(0, len(raw), 3)]
        sampled[corner] = tuple(
            statistics.median(px[channel] for px in pixels)
            for channel in range(3))
    return sampled


def transformed_image(transform: str, size: int = 256) -> Image.Image:
    """Marcador sintético com a transformação diedral aplicada."""
    _check(transform in _PIL_TRANSPOSE,
           f"Transformação desconhecida: {transform}")
    image = uv_orientation.synthetic_image(size).convert("RGB")
    operation = _PIL_TRANSPOSE[transform]
    return image if operation is None else image.transpose(operation)


def _scale(image: Image.Image, factor: float) -> Image.Image:
    return image.point(lambda c: max(0, min(255, round(c * factor))))


def _noise(image: Image.Image, sigma: float, seed: int) -> Image.Image:
    rng = random.Random(seed)
    noisy = image.copy()
    pixels = noisy.load()
    for y in range(noisy.height):
        for x in range(noisy.width):
            pixels[x, y] = tuple(
                max(0, min(255, round(c + rng.gauss(0, sigma))))
                for c in pixels[x, y])
    return noisy


def _jpeg(image: Image.Image, quality: int) -> Image.Image:
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=quality)
    buffer.seek(0)
    decoded = Image.open(buffer)
    decoded.load()
    return decoded.convert("RGB")


# Cenário -> (função de degradação, amostragem) ; vereditos esperados
# são medidos, não presumidos, em degradation_report().
_SCENARIOS = {
    "exposure_0.5": lambda im: _scale(im, 0.5),
    "exposure_0.35": lambda im: _scale(im, 0.35),
    "noise_sigma40": lambda im: _noise(im, 40.0, seed=7),
    "jpeg_q30": lambda im: _jpeg(im, 30),
    "blur_down64": lambda im: im.filter(
        ImageFilter.GaussianBlur(6)).resize((64, 64)),
    "monochrome": lambda im: im.convert("L").convert("RGB"),
}


def degradation_report() -> dict:
    """Arnês sintético: 8 transformações × cenários de degradação.

    Para cada cenário conta, entre as 8 transformações, quantas o
    classificador cru (pixel único) e o de cromaticidade (mediana)
    classificam corretamente, recusam (ambiguous/incompatible) ou
    classificam errado — erro silencioso é o resultado a evitar.
    """
    scenarios = {}
    for name, degrade in _SCENARIOS.items():
        tally = {"raw_correct": 0, "raw_refused": 0, "raw_wrong": 0,
                 "chroma_correct": 0, "chroma_refused": 0,
                 "chroma_wrong": 0}
        for transform in uv_orientation.TRANSFORMS:
            image = degrade(transformed_image(transform))
            raw = uv_orientation.classify(
                uv_orientation.sample_corners(image))
            chroma = classify_chromaticity(sample_corners_median(image))
            for prefix, result in (("raw", raw), ("chroma", chroma)):
                if result["verdict"] != "classified":
                    tally[f"{prefix}_refused"] += 1
                elif result["transform"] == transform:
                    tally[f"{prefix}_correct"] += 1
                else:
                    tally[f"{prefix}_wrong"] += 1
        scenarios[name] = tally
    return {
        "transforms": len(uv_orientation.TRANSFORMS),
        "scenarios": scenarios,
        "evidence": "D",
        "native_ready": False,
        "control_entry_untouched": 674,
    }


def to_markdown() -> str:
    report = degradation_report()
    lines = [
        "# Robustez de captura do marcador de orientação",
        "",
        ("Evidência D (ferramenta local, arte sintética). O "
        "classificador cru de cantos (`backend/uv_orientation.py`, "
        "distâncias RGB absolutas) recusa uma captura perfeita apenas "
        "escurecida: exposição 0,55 já é `incompatible` nas 8 "
        "transformações. `backend/capture_robustness.py` adiciona "
        "classificação por cromaticidade (invariante a exposição/"
        "gamma) e amostragem por mediana da região do canto. "
        "`native_ready=false`; alvo PPSA38500, 01.002.002, FW 13.60, "
        "entrada 1019, controle 674 intacto."),
        "",
        "## Arnês sintético (8 transformações por cenário)",
        "",
        ("| Cenário | Cru: certo/recusa/errado | "
         "Cromaticidade+mediana: certo/recusa/errado |"),
        "|---|---|---|",
    ]
    for name, tally in report["scenarios"].items():
        lines.append(
            f"| {name} | {tally['raw_correct']}/{tally['raw_refused']}/"
            f"{tally['raw_wrong']} | {tally['chroma_correct']}/"
            f"{tally['chroma_refused']}/{tally['chroma_wrong']} |")
    lines += [
        "",
        "## Limites honestos",
        "",
        ("- Cromaticidade apaga intensidade e tint: serve só para "
        "orientação. Sob hipótese monocromática todos os cantos viram "
        "cinza e o veredito é `incompatible` — nunca uma orientação "
        "deduzida de luminância."),
        ("- Canto com soma RGB < 30 recusa (`incompatible`): "
        "cromaticidade de canto quase preto é instável sob ruído."),
        ("- Na sessão conjunta o uso é opt-in "
        "(`chromaticity_fallback=True`) e só entra quando o cru "
        "recusa; o veredito cru fica registrado ao lado."),
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--markdown", action="store_true",
                        help="imprime docs/CAPTURE_ROBUSTNESS.md")
    args = parser.parse_args()
    if args.markdown:
        print(to_markdown(), end="")
    else:
        print(json.dumps(degradation_report(), indent=2,
                         ensure_ascii=False))


if __name__ == "__main__":
    main()
