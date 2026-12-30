"""Amostragem em perspectiva dos marcadores de orientação e de alfa.

Os amostradores existentes (``capture_robustness.sample_corners_median``
e os centros de patch do marcador de alfa) pressupõem uma imagem
recortada e alinhada aos eixos. Uma observação real autorizada tende a
ser uma foto de tela ou da peça: o marcador aparece como um
quadrilátero qualquer (rotação, perspectiva, margem ao redor). Sem
correção, amostrar cantos por caixa alinhada mistura fundo e patches
vizinhos e o classificador recusa — ou pior, classifica errado.

Este módulo recebe a imagem e o quadrilátero do marcador em ordem
geométrica (tl, tr, br, bl — cantos da foto, **não** identificados pela
cor, senão a transformação UV seria apagada por construção), estima a
homografia UV→foto e amostra por mediana de região:

- ``sample_orientation_corners``: centros dos quadrados de canto do
  marcador de orientação, prontos para
  ``capture_robustness.classify_chromaticity``;
- ``sample_channel_patches``: centros da grade 3×2 do marcador de
  canais R/G/B, prontos para ``channel_observation.classify`` (a
  família direta/tint segue inseparável: ``ambiguous``, nunca
  classificação inventada);
- ``sample_alpha_patches``: centros da grade 6×2 do marcador de alfa,
  prontos para ``alpha_capture_robustness.classify_per_channel_gain``.

Portões de qualidade (recusa honesta, nunca amostragem inventada):
quadrilátero convexo, sem auto-interseção, aresta mínima ≥ 48 px,
janela de amostragem dentro da imagem. O raio da janela é fração da
menor aresta, para ficar dentro do patch mesmo sob perspectiva forte.

``warp_report`` roda o arnês sintético: renderiza os marcadores, aplica
warp em perspectiva conhecido (com exposição/ruído) e verifica que a
amostragem recupera a transformação/hipótese. Evidência da ferramenta:
D (local, sintética); hipóteses seguem E; ``native_ready=false``.
Alvo: PPSA38500, 01.002.002, FW 13.60, entrada 1019, controle 674
intacto, arte sintética.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import statistics

from PIL import Image, ImageChops

from . import (
    alpha_capture_robustness,
    alpha_observation,
    capture_robustness,
    channel_observation,
    uv_orientation,
)
from .mask_flags import TARGET

MIN_EDGE_PX = 48.0        # aresta mínima do quadrilátero na foto
WINDOW_FRACTION = 0.04    # raio da janela, fração da menor aresta
_UV_CORNERS = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))


class PerspectiveSamplingError(ValueError):
    """Quadrilátero ou imagem de observação inválidos."""


def _check(condition, message):
    if not condition:
        raise PerspectiveSamplingError(message)


def _solve(matrix, vector):
    """Eliminação gaussiana com pivô parcial (sistema pequeno)."""
    size = len(vector)
    rows = [list(matrix[i]) + [vector[i]] for i in range(size)]
    for col in range(size):
        pivot = max(range(col, size), key=lambda r: abs(rows[r][col]))
        _check(abs(rows[pivot][col]) > 1e-12, "Sistema singular.")
        rows[col], rows[pivot] = rows[pivot], rows[col]
        for row in range(col + 1, size):
            factor = rows[row][col] / rows[col][col]
            for k in range(col, size + 1):
                rows[row][k] -= factor * rows[col][k]
    out = [0.0] * size
    for row in range(size - 1, -1, -1):
        rest = sum(rows[row][k] * out[k] for k in range(row + 1, size))
        out[row] = (rows[row][size] - rest) / rows[row][row]
    return out


def homography(source, dest):
    """Homografia (8 coeficientes) que leva 4 pontos ``source`` a ``dest``.

    ``apply_homography(h, x, y)`` devolve o ponto mapeado. Os pontos são
    pares (x, y) na mesma ordem nos dois lados.
    """
    _check(len(source) == 4 and len(dest) == 4,
           "Homografia exige exatamente 4 correspondências.")
    matrix, vector = [], []
    for (x, y), (u, v) in zip(source, dest):
        matrix.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        vector.append(u)
        matrix.append([0, 0, 0, x, y, 1, -v * x, -v * y])
        vector.append(v)
    return tuple(_solve(matrix, vector))


def apply_homography(coeffs, x, y):
    a, b, c, d, e, f, g, h = coeffs
    denom = g * x + h * y + 1.0
    _check(abs(denom) > 1e-12, "Ponto no horizonte da homografia.")
    return ((a * x + b * y + c) / denom, (d * x + e * y + f) / denom)


def _cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def validate_quad(quad, image_size=None):
    """Valida o quadrilátero tl/tr/br/bl; devolve as arestas (px)."""
    _check(len(quad) == 4, "Quadrilátero exige 4 cantos (tl, tr, br, bl).")
    points = []
    for point in quad:
        _check(len(point) == 2 and all(
            isinstance(c, (int, float)) and math.isfinite(c) for c in point),
            f"Canto inválido: {point!r}")
        points.append((float(point[0]), float(point[1])))
    edges = []
    for i in range(4):
        p, q = points[i], points[(i + 1) % 4]
        edges.append(math.dist(p, q))
    _check(min(edges) >= MIN_EDGE_PX,
           f"Aresta mínima {min(edges):.1f}px < {MIN_EDGE_PX:.0f}px: "
           "marcador pequeno demais para amostrar.")
    signs = []
    for i in range(4):
        signs.append(_cross(points[i], points[(i + 1) % 4],
                            points[(i + 2) % 4]))
    _check(all(s > 0 for s in signs) or all(s < 0 for s in signs),
           "Quadrilátero não convexo ou auto-intersectante (ordem "
           "tl/tr/br/bl incorreta?).")
    if image_size is not None:
        width, height = image_size
        for x, y in points:
            _check(0 <= x < width and 0 <= y < height,
                   "Canto do quadrilátero fora da imagem.")
    return points, edges


def _sample_median(rgb, center, radius):
    cx, cy = center
    _check(radius <= cx < rgb.width - radius
           and radius <= cy < rgb.height - radius,
           "Janela de amostragem fora da imagem.")
    box = (int(cx - radius), int(cy - radius),
           int(cx + radius) + 1, int(cy + radius) + 1)
    raw = rgb.crop(box).tobytes()
    pixels = [tuple(raw[i:i + 3]) for i in range(0, len(raw), 3)]
    return tuple(statistics.median(px[ch] for px in pixels)
                 for ch in range(3))


def sample_uv_points(image, quad, uv_points):
    """Amostra (mediana) os pontos UV dados dentro do quadrilátero."""
    points, edges = validate_quad(quad, image.size)
    coeffs = homography(_UV_CORNERS, points)
    radius = max(2.0, WINDOW_FRACTION * min(edges))
    rgb = image.convert("RGB")
    return [_sample_median(rgb, apply_homography(coeffs, u, v), radius)
            for u, v in uv_points]


def sample_orientation_corners(image, quad):
    """Cores dos 4 cantos do marcador de orientação sob perspectiva."""
    edge = uv_orientation.CORNER_FRACTION
    centers = {"tl": (edge / 2, edge / 2), "tr": (1 - edge / 2, edge / 2),
               "br": (1 - edge / 2, 1 - edge / 2),
               "bl": (edge / 2, 1 - edge / 2)}
    sampled = sample_uv_points(image, quad,
                               [centers[c] for c in uv_orientation.CORNERS])
    return dict(zip(uv_orientation.CORNERS, sampled))


def sample_channel_patches(image, quad):
    """Cores dos 6 patches R/G/B do slot 4 sob perspectiva (grade 3×2)."""
    uv_points = [((index % 3 + 0.5) / 3, (index // 3 + 0.5) / 2)
                 for index in range(len(channel_observation.PATCH_NAMES))]
    sampled = sample_uv_points(image, quad, uv_points)
    return dict(zip(channel_observation.PATCH_NAMES, sampled))


def sample_alpha_patches(image, quad):
    """Cores dos 12 patches do marcador de alfa sob perspectiva."""
    uv_points = [((index % 6 + 0.5) / 6, (index // 6 + 0.5) / 2)
                 for index in range(len(alpha_observation.PATCHES))]
    sampled = sample_uv_points(image, quad, uv_points)
    return dict(zip(alpha_observation.PATCH_NAMES, sampled))


def classify_orientation_photo(image, quad):
    """Amostra em perspectiva + classificação por cromaticidade."""
    verdict = capture_robustness.classify_chromaticity(
        sample_orientation_corners(image, quad))
    verdict["method"] = "perspective_chromaticity"
    return verdict


def classify_channel_photo(image, quad):
    """Amostra em perspectiva + classificação de canais R/G/B.

    A família direta/tint é inseparável com sombreamento livre (ver
    ``channel_observation.separability``): sob foto ela continua
    ``ambiguous`` com candidatos restritos à família — a perspectiva
    não cria separação que o marcador não tem.
    """
    verdict = channel_observation.classify(
        sample_channel_patches(image, quad))
    verdict["method"] = "perspective_channel"
    return verdict


def classify_alpha_photo(image, quad):
    """Amostra em perspectiva + classificação de alfa por ganho/canal."""
    verdict = alpha_capture_robustness.classify_per_channel_gain(
        sample_alpha_patches(image, quad))
    verdict["method"] = "perspective_per_channel_gain"
    return verdict


# --- Arnês sintético -----------------------------------------------------

def _warp(source: Image.Image, quad, canvas=(640, 640),
          background=(24, 24, 28)) -> Image.Image:
    """Projeta ``source`` (quadrada) no quadrilátero da foto sintética."""
    size = source.width
    src_corners = ((0, 0), (size, 0), (size, size), (0, size))
    coeffs = homography(quad, src_corners)  # foto -> fonte (PIL PERSPECTIVE)
    return source.transform(canvas, Image.PERSPECTIVE, coeffs,
                            resample=Image.BILINEAR, fillcolor=background)


def _seeded_noise_channel(size, sigma, rng):
    """Canal de ruído ~N(128, sigma) reproduzível a partir de ``rng``.

    ``Image.effect_noise`` não aceita semente: os arneses que usam
    ``_degrade`` variavam entre execuções (medido em 20/12/2026: os
    dois casos não prontos do refino de quadrilátero classificavam
    numa reexecução isolada). Aqui a média de 4 uniformes de
    ``randbytes`` (Irwin–Hall, desvio 255/sqrt(48) ≈ 36,8) é
    reescalada para ``sigma`` por LUT; caudas truncadas em
    ±3,46σ, registrado — a mediana de região absorve σ≤6.
    """
    width, height = size
    uniforms = [Image.frombytes("L", size, rng.randbytes(width * height))
                for _ in range(4)]
    total = ImageChops.add(
        ImageChops.add(uniforms[0], uniforms[1], scale=2.0),
        ImageChops.add(uniforms[2], uniforms[3], scale=2.0),
        scale=2.0)
    # total ≈ média de 4 uniformes (0–255, desvio ≈36,8).
    factor = sigma * math.sqrt(48) / 255
    return total.point(
        lambda c: max(0, min(255, round(128 + (c - 127.5) * factor))))


def _degrade(image, exposure=1.0, noise=0.0, seed=7):
    out = image.point(lambda c: max(0, min(255, round(c * exposure))))
    if noise:
        rng = random.Random(seed)
        channels = [_seeded_noise_channel(out.size, noise, rng)
                    for _ in range(3)]
        merged = Image.merge("RGB", channels)
        out = ImageChops.add(out, merged, scale=1.0, offset=-128)
    return out


QUADS = {
    "inset_aligned": ((80, 80), (560, 80), (560, 560), (80, 560)),
    "rotated_15deg": ((170, 60), (580, 170), (470, 580), (60, 470)),
    "perspective_trapezoid": ((140, 90), (500, 90), (590, 570), (50, 570)),
    "perspective_side": ((90, 140), (470, 60), (560, 500), (120, 580)),
}


def channel_marker_image(hypothesis, size=600) -> Image.Image:
    """Renderiza a grade 3×2 como prevista sob ``hypothesis`` (sintético)."""
    predicted = channel_observation.predictions()[hypothesis]
    source = Image.new("RGB", (size, size))
    for index, name in enumerate(channel_observation.PATCH_NAMES):
        col, row = index % 3, index // 3
        color = tuple(round(c) for c in predicted[name])
        source.paste(color, (col * size // 3, row * size // 2,
                             (col + 1) * size // 3, (row + 1) * size // 2))
    return source


def warp_report() -> dict:
    """Warp sintético: orientação (8), canais (10) e alfa (7 hipóteses)."""
    orientation = {}
    for quad_name, quad in QUADS.items():
        for transform in uv_orientation.TRANSFORMS:
            photo = _degrade(
                _warp(capture_robustness.transformed_image(transform, 512),
                      quad), exposure=0.6, noise=6.0)
            verdict = classify_orientation_photo(photo, quad)
            orientation[f"{quad_name}/{transform}"] = {
                "verdict": verdict["verdict"],
                "classified_as": verdict.get("transform"),
                "correct": verdict.get("transform") == transform,
            }
    channel = {}
    for quad_name, quad in QUADS.items():
        for hypothesis in channel_observation.HYPOTHESES:
            photo = _degrade(
                _warp(channel_marker_image(hypothesis), quad),
                exposure=0.75, noise=4.0)
            verdict = classify_channel_photo(photo, quad)
            # Correto = classificado exato, ou ambíguo contendo a
            # hipótese (caso esperado só da família direta/tint).
            correct = (
                verdict["hypothesis"] == hypothesis
                or (verdict["verdict"] == "ambiguous"
                    and hypothesis in verdict["candidates"]))
            channel[f"{quad_name}/{hypothesis}"] = {
                "verdict": verdict["verdict"],
                "classified_as": verdict["hypothesis"],
                "candidates": verdict["candidates"],
                "correct": correct,
            }
    alpha = {}
    for quad_name, quad in QUADS.items():
        for hypothesis in alpha_observation.HYPOTHESES:
            simulated = alpha_observation.simulate(hypothesis)
            source = Image.new("RGB", (600, 600))
            for index, (name, _rgb, _a) in enumerate(
                    alpha_observation.PATCHES):
                col, row = index % 6, index // 6
                color = tuple(round(c) for c in simulated[name])
                source.paste(color, (col * 100, row * 300,
                                     (col + 1) * 100, (row + 1) * 300))
            photo = _degrade(_warp(source, quad), exposure=0.75, noise=4.0)
            verdict = classify_alpha_photo(photo, quad)
            alpha[f"{quad_name}/{hypothesis}"] = {
                "verdict": verdict["verdict"],
                "classified_as": verdict["hypothesis"],
                "correct": verdict["hypothesis"] == hypothesis,
            }
    return {
        "target": TARGET,
        "orientation": orientation,
        "channel": channel,
        "alpha": alpha,
        "orientation_correct": sum(v["correct"] for v in orientation.values()),
        "orientation_total": len(orientation),
        "channel_correct": sum(v["correct"] for v in channel.values()),
        "channel_total": len(channel),
        "alpha_correct": sum(v["correct"] for v in alpha.values()),
        "alpha_total": len(alpha),
        "evidence": "D",
        "native_ready": False,
        "note": ("Foto sintética com warp conhecido; quadrilátero dado, "
                 "não detectado. Hipóteses seguem E sem observação real "
                 "autorizada."),
    }


def to_markdown(report=None) -> str:
    report = report or warp_report()
    lines = [
        "# Amostragem em perspectiva dos marcadores",
        "",
        "Gerado por `backend/perspective_sampling.py` (arnês sintético,",
        "evidência D; hipóteses E; `native_ready=false`). O quadrilátero",
        "é dado em ordem geométrica tl/tr/br/bl da foto — identificar os",
        "cantos pela cor apagaria a transformação UV. Detecção automática",
        "do quadrilátero fica fora do escopo.",
        "",
        (f"- Orientação: {report['orientation_correct']}/"
        f"{report['orientation_total']} corretas "
        "(4 quadriláteros × 8 transformações, exposição 0,6, ruído σ6)."),
        (f"- Canais: {report['channel_correct']}/"
        f"{report['channel_total']} corretas (4 quadriláteros × 10 "
        "hipóteses, exposição 0,75, ruído σ4; família direta/tint "
        "conta como correta só como `ambiguous` contendo a hipótese)."),
        (f"- Alfa: {report['alpha_correct']}/{report['alpha_total']} "
        "corretas (4 quadriláteros × 7 hipóteses, exposição 0,75, "
        "ruído σ4)."),
        (f"- Portões: quadrilátero convexo, aresta mínima "
        f"{MIN_EDGE_PX:.0f}px, janela de mediana dentro da imagem; "
        "violação recusa com erro, nunca amostra inventada."),
        "",
        "| Caso | Veredito | Classificado como | Correto |",
        "|---|---|---|---|",
    ]
    for section in ("orientation", "channel", "alpha"):
        for case, result in report[section].items():
            lines.append(
                f"| {section}: {case} | {result['verdict']} | "
                f"{result['classified_as']} | "
                f"{'sim' if result['correct'] else 'não'} |")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--markdown", action="store_true")
    args = parser.parse_args()
    report = warp_report()
    print(to_markdown(report) if args.markdown
          else json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
