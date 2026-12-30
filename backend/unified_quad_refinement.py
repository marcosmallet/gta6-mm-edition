"""Refino automático do quadrilátero do marcador unificado.

Todos os classificadores de foto pressupõem o quadrilátero
geométrico (tl/tr/br/bl do UV) marcado à mão na foto. Medido neste
ciclo (foto sintética em perspectiva, aresta ~480 px): deslocar a
marcação até ~30 px (~6% da aresta) ainda classifica, mas 40 px, ou
escala 0,85/1,15, ou um canto 40 px fora, derrubam a leitura para
``incompatible`` — um penhasco, não uma degradação suave, porque os
centros de amostragem cruzam para o patch vizinho. Na peça real os
cantos do UV podem nem ser marcos visíveis (costura/borda da
estampa), então erro de marcação dessa ordem é plausível.

Este módulo procura um quadrilátero melhor perto do marcado:

- escore rápido: warp da foto para 256×256 pelo quadrilátero
  candidato, amostragem por mediana 5×5 nos 22 centros de cada
  transformação candidata e melhor RMSE do modelo conjunto via
  estatísticas suficientes pré-computadas (inversa da matriz normal
  por combinação canal×alfa; ``alpha_blend_linear`` aproximado por
  ``alpha_blend_srgb`` só no escore — o piso sob blend linear fica
  ~12 RMSE, registrado). ~0,01 s por avaliação, contra ~0,3 s da
  classificação completa: a busca inteira leva segundos;
- busca: partidas grosseiras (translações ±32/±64 px e escalas
  0,85/0,92/1,08/1,15 em torno do centroide) + descida por
  coordenadas multi-escala (translação, escala e cada canto),
  com deslocamento de cada canto limitado a 20% da menor aresta
  do quadrilátero marcado — o refino corrige a marcação, não
  procura o marcador em outro lugar da foto;
- aceitação honesta: o quadrilátero refinado só é usado se o
  escore rápido cair a ≤60% do inicial, e o veredito continua
  sendo o da cascata completa (``unified_session``) com todos os
  portões dela. Sem marcador na foto, o refino não inventa um
  pronto (medido: fundo uniforme e quadrilátero longe do marcador
  seguem ``incompatible``/não resolvidos). O quadrilátero refinado
  **não** é geometria verdadeira: os patches são grandes e há um
  platô de quadriláteros com RMSE baixo (erro de canto de dezenas
  de px no arnês) — ele só precisa pôr os centros de amostragem
  dentro dos patches certos.

Evidência da ferramenta: D (local, sintética). Hipóteses seguem E;
``native_ready=false``. Alvo: PPSA38500, 01.002.002, FW 13.60,
entrada 1019, controle 674 intacto, arte sintética.
"""

from __future__ import annotations

import argparse
import json
import math
import statistics

from PIL import Image

from . import (
    alpha_observation,
    channel_observation,
    perspective_sampling,
    unified_session,
    uv_orientation,
)
from . import unified_marker as um

WARP_SIZE = 256
# Deslocamento máximo de cada canto, fração da menor aresta marcada.
MAX_DISPLACEMENT_FRACTION = 0.20
# O refinado só substitui o marcado se o escore cair a esta fração.
IMPROVEMENT_RATIO = 0.60
_MEDIAN_OFFSETS = (-6, -3, 0, 3, 6)


class UnifiedQuadRefinementError(ValueError):
    """Foto/quadrilátero inválidos para o refino."""


def _check(condition, message):
    if not condition:
        raise UnifiedQuadRefinementError(message)


def _weights(alpha_hypothesis, alpha):
    # Só no escore rápido: blend linear aproximado pelo sRGB (piso
    # ~12 RMSE sob blend linear verdadeiro; a classificação completa
    # decide). As demais hipóteses já são lineares nos parâmetros.
    if alpha_hypothesis == "alpha_blend_linear":
        alpha_hypothesis = "alpha_blend_srgb"
    return alpha_observation._weights(alpha_hypothesis, alpha)


def _build_combos():
    """(canal, alfa, linhas (p, q, rgb pós-canal), inversa normal)."""
    sources = [rgba for _group, _name, _box, rgba in um.REGIONS]
    combos = []
    for channel in channel_observation.HYPOTHESES:
        channel_rgb = [um.apply_channel(channel, rgba[:3])
                       for rgba in sources]
        for alpha_hypothesis in alpha_observation.HYPOTHESES:
            matrix = [[0.0] * 4 for _ in range(4)]
            rows = []
            for chan, rgba in zip(channel_rgb, sources, strict=True):
                p, q = _weights(alpha_hypothesis, rgba[3])
                rows.append((p, q, chan))
                for c in range(3):
                    a = p * chan[c]
                    matrix[0][0] += a * a
                    matrix[0][1 + c] += a * q
                    matrix[1 + c][0] += a * q
                    matrix[1 + c][1 + c] += q * q
            for i in range(4):
                matrix[i][i] += 1e-6  # combinações singulares (q=0)
            inverse_columns = [
                um._solve([row[:] for row in matrix],
                          [1.0 if i == j else 0.0 for i in range(4)])
                for j in range(4)]
            inverse = [[inverse_columns[j][i] for j in range(4)]
                       for i in range(4)]
            combos.append((channel, alpha_hypothesis, rows, inverse))
    return tuple(combos)


_COMBOS = _build_combos()
_CENTERS = {
    transform: [(u * WARP_SIZE, v * WARP_SIZE)
                for u, v in um.placed_centers(transform)]
    for transform in uv_orientation.TRANSFORMS
}


def fast_score(image, quad):
    """Melhor RMSE aproximado do modelo conjunto sob ``quad``.

    Devolve ``(rmse, combinação)``. Aproximações registradas no
    docstring do módulo; serve para buscar o quadrilátero, nunca
    para decidir o veredito.
    """
    points, _edges = perspective_sampling.validate_quad(
        quad, image.size)
    coeffs = perspective_sampling.homography(
        ((0, 0), (WARP_SIZE, 0), (WARP_SIZE, WARP_SIZE), (0, WARP_SIZE)),
        points)
    warped = image.transform(
        (WARP_SIZE, WARP_SIZE), Image.PERSPECTIVE, coeffs,
        resample=Image.BILINEAR, fillcolor=(0, 0, 0)).convert("RGB")
    pixels = warped.load()
    best_rmse = math.inf
    best = None
    for transform, centers in _CENTERS.items():
        observed = []
        for x, y in centers:
            xi, yi = int(x), int(y)
            values = [[], [], []]
            for dy in _MEDIAN_OFFSETS:
                for dx in _MEDIAN_OFFSETS:
                    pixel = pixels[min(WARP_SIZE - 1, max(0, xi + dx)),
                                   min(WARP_SIZE - 1, max(0, yi + dy))]
                    for c in range(3):
                        values[c].append(pixel[c])
            observed.append(tuple(statistics.median(v) for v in values))
        sum_squares = sum(v * v for obs in observed for v in obs)
        for channel, alpha_hypothesis, rows, inverse in _COMBOS:
            vector = [0.0] * 4
            for (p, q, chan), obs in zip(rows, observed, strict=True):
                vector[0] += p * (chan[0] * obs[0] + chan[1] * obs[1]
                                  + chan[2] * obs[2])
                vector[1] += q * obs[0]
                vector[2] += q * obs[1]
                vector[3] += q * obs[2]
            theta = [sum(inverse[i][j] * vector[j] for j in range(4))
                      for i in range(4)]
            sse = sum_squares - sum(theta[i] * vector[i]
                                    for i in range(4))
            rmse = math.sqrt(max(sse, 0.0) / (len(observed) * 3))
            if rmse < best_rmse:
                best_rmse = rmse
                best = {"transform": transform, "channel": channel,
                        "alpha": alpha_hypothesis}
    return best_rmse, best


def refine_quad(image, quad) -> dict:
    """Procura quadrilátero melhor perto do marcado (ver docstring).

    Devolve o quadrilátero refinado, escores inicial/final, se a
    melhora passa no portão de uso (≤60% do escore inicial) e o
    número de avaliações. Não classifica: quem decide é a cascata.
    """
    points, edges = perspective_sampling.validate_quad(
        quad, image.size)
    max_displacement = MAX_DISPLACEMENT_FRACTION * min(edges)
    centroid = (sum(p[0] for p in points) / 4,
                sum(p[1] for p in points) / 4)
    current = [list(point) for point in points]
    best_score, best_combo = fast_score(image, current)
    initial_score = best_score
    evaluations = 1

    def try_candidate(candidate):
        nonlocal current, best_score, best_combo, evaluations
        if any(math.dist(candidate[i], points[i]) > max_displacement
               for i in range(4)):
            return False
        try:
            perspective_sampling.validate_quad(candidate, image.size)
        except ValueError:
            return False
        score, combo = fast_score(image, candidate)
        evaluations += 1
        if score < best_score - 1e-9:
            current = [list(point) for point in candidate]
            best_score, best_combo = score, combo
            return True
        return False

    # Partidas grosseiras a partir do marcado: translações e escalas.
    coarse = max(16.0, min(edges) / 15)
    for dx in (-2 * coarse, -coarse, 0.0, coarse, 2 * coarse):
        for dy in (-2 * coarse, -coarse, 0.0, coarse, 2 * coarse):
            if dx or dy:
                try_candidate([(x + dx, y + dy) for x, y in points])
    for factor in (0.85, 0.92, 1.08, 1.15):
        try_candidate([(centroid[0] + (x - centroid[0]) * factor,
                        centroid[1] + (y - centroid[1]) * factor)
                       for x, y in points])

    # Descida por coordenadas multi-escala: modos globais + cantos.
    step = 1.5 * coarse
    while step >= 2.0:
        improved = True
        while improved:
            improved = False
            for dx, dy in ((step, 0), (-step, 0), (0, step), (0, -step)):
                if try_candidate([(x + dx, y + dy)
                                  for x, y in current]):
                    improved = True
            for factor in (1 + step / min(edges),
                           1 - step / min(edges)):
                if try_candidate(
                        [(centroid[0] + (x - centroid[0]) * factor,
                          centroid[1] + (y - centroid[1]) * factor)
                         for x, y in current]):
                    improved = True
            for i in range(4):
                for j in range(2):
                    for delta in (step, -step):
                        candidate = [list(point) for point in current]
                        candidate[i][j] += delta
                        if try_candidate(candidate):
                            improved = True
                # Diagonais: erro de marcação num canto costuma ser
                # diagonal (ex.: +60,+60) e a descida só em eixos
                # fica presa em mínimo local conforme o ruído
                # (medido: corner60, seed 2, RMSE 23 sem diagonais).
                for dx in (step, -step):
                    for dy in (step, -step):
                        candidate = [list(point) for point in current]
                        candidate[i][0] += dx
                        candidate[i][1] += dy
                        if try_candidate(candidate):
                            improved = True
        step /= 2

    return {
        "quad_marked": [list(point) for point in points],
        "quad_refined": current,
        "initial_fast_rmse": round(initial_score, 3),
        "refined_fast_rmse": round(best_score, 3),
        "best_combination_fast": best_combo,
        "improvement_ratio": (round(best_score / initial_score, 3)
                              if initial_score > 0 else None),
        "usable": bool(initial_score > 0
                       and best_score <= IMPROVEMENT_RATIO
                       * initial_score),
        "max_displacement_px": round(max_displacement, 1),
        "evaluations": evaluations,
        "evidence": "D",
        "native_ready": False,
        "note": ("Quadrilátero refinado não é geometria verdadeira "
                 "(platô de RMSE baixo); só alinha os centros de "
                 "amostragem. O veredito é da cascata completa."),
    }


def _ready(verdict) -> bool:
    dimensions = verdict["dimensions"]
    return bool(
        dimensions["transform"]["resolved"]
        and dimensions["alpha"]["resolved"]
        and (dimensions["channel"]["resolved"]
             or verdict.get("channel_family_ambiguity")))


def evaluate_photo(image, quad, provenance,
                   max_stage="joint_local") -> dict:
    """Sessão em cascata com refino do quadrilátero quando preciso.

    Se a leitura escalar no quadrilátero marcado já está pronta com
    RMSE dentro do portão da cascata, nada é refinado. Senão o
    quadrilátero é refinado e, se a melhora passar no portão, a
    cascata completa roda no refinado; sem melhora suficiente, roda
    no marcado (comportamento anterior, sem custo escondido).
    """
    plain = um.classify_photo(image, quad)
    if _ready(plain) and plain["best"]["rmse"] <= \
            unified_session.ACCEPT_MAX_RMSE:
        session = unified_session.evaluate_photo(
            image, quad, provenance, max_stage=max_stage)
        session["quad_refinement"] = {"attempted": False,
                                      "reason": "marked_quad_ready"}
        return session
    refinement = refine_quad(image, quad)
    used_quad = (refinement["quad_refined"] if refinement["usable"]
                 else quad)
    session = unified_session.evaluate_photo(
        image, used_quad, provenance, max_stage=max_stage)
    session["quad_refinement"] = {"attempted": True, **refinement,
                                  "used_refined": refinement["usable"]}
    session["sampling"]["quad_marked"] = [list(point) for point in quad]
    return session


# --- Arnês sintético -----------------------------------------------------

HARNESS_TRUTHS = (
    ("identity", "slot4_direct_rgb", "alpha_blend_srgb"),
    ("rot90_cw", "perm_grb", "alpha_blend_linear"),
    ("flip_top_bottom", "grayscale_luma", "alpha_ignored"),
)


def _perturbed_quads(quad):
    centroid = (sum(p[0] for p in quad) / 4,
                sum(p[1] for p in quad) / 4)
    return {
        "shift40": [(x + 40, y) for x, y in quad],
        "shift-40+30": [(x - 40, y + 30) for x, y in quad],
        "scale0.85": [(centroid[0] + (x - centroid[0]) * 0.85,
                       centroid[1] + (y - centroid[1]) * 0.85)
                      for x, y in quad],
        "scale1.15": [(centroid[0] + (x - centroid[0]) * 1.15,
                       centroid[1] + (y - centroid[1]) * 1.15)
                      for x, y in quad],
        "corner60": [(quad[0][0] + 60, quad[0][1] + 60)]
        + list(quad[1:]),
    }


def refinement_report() -> dict:
    """Arnês: erro de marcação × veredito antes/depois do refino."""
    quad = perspective_sampling.QUADS["perspective_trapezoid"]
    rows = []
    for truth in HARNESS_TRUTHS:
        image = um.render_observed_image(*truth, size=512)
        photo = perspective_sampling._degrade(
            perspective_sampling._warp(image, quad),
            exposure=0.85, noise=3.0)
        for name, marked in _perturbed_quads(quad).items():
            before = um.classify_photo(photo, marked)
            refinement = refine_quad(photo, marked)
            after = um.classify_photo(
                photo, refinement["quad_refined"])
            rows.append({
                "truth": list(truth),
                "perturbation": name,
                "before": {"verdict": before["verdict"],
                           "rmse": round(before["best"]["rmse"], 2),
                           "ready": _ready(before)},
                "refinement_usable": refinement["usable"],
                "evaluations": refinement["evaluations"],
                "after": {"verdict": after["verdict"],
                          "rmse": round(after["best"]["rmse"], 2),
                          "ready": _ready(after),
                          "transform": after["best"]["transform"],
                          "alpha": after["best"]["alpha"]},
            })
    return {
        "target": um.TARGET,
        "rows": rows,
        "ready_before": sum(r["before"]["ready"] for r in rows),
        "ready_after": sum(r["after"]["ready"] for r in rows),
        "evidence": "D",
        "native_ready": False,
    }


def to_markdown(report=None) -> str:
    report = report or refinement_report()
    lines = [
        "# Refino do quadrilátero do marcador unificado",
        "",
        ("Erro de marcação do quadrilátero geométrico tem um "
         "penhasco: até ~6% da aresta classifica, além disso os "
         "centros cruzam para o patch vizinho e a leitura vira "
         "`incompatible`. O refino procura quadrilátero melhor "
         "perto do marcado (deslocamento ≤20% da menor aresta) "
         "minimizando um escore rápido do modelo conjunto "
         "(warp 256×256 + estatísticas suficientes; blend linear "
         "aproximado por sRGB só no escore, piso ~12 RMSE). O "
         "refinado só é usado se o escore cair a ≤60% do inicial "
         "e o veredito continua sendo o da cascata completa. "
         "Quadrilátero refinado não é geometria verdadeira: há "
         "platô de RMSE baixo e o erro de canto pode seguir de "
         "dezenas de px — ele só alinha os centros de amostragem."),
        "",
        (f"Arnês sintético (3 verdades × 5 perturbações, foto em "
         f"perspectiva, exposição 0,85, ruído 3): prontos antes "
         f"{report['ready_before']}/{len(report['rows'])}, depois "
         f"{report['ready_after']}/{len(report['rows'])}."),
        "",
        "| Verdade | Perturbação | Antes (RMSE) | Depois (RMSE) |",
        "|---|---|---|---|",
    ]
    for row in report["rows"]:
        lines.append(
            f"| {'/'.join(row['truth'])} | {row['perturbation']} "
            f"| {row['before']['verdict']} ({row['before']['rmse']}) "
            f"| {row['after']['verdict']} ({row['after']['rmse']}) |")
    lines += [
        "",
        ("Controles negativos medidos: fundo uniforme e "
         "quadrilátero longe do marcador seguem não prontos após "
         "o refino (sem marcador inventado); foto com gamma 0,65 "
         "+ deslocamento de 40 px tem o quadrilátero recuperado "
         "pelo refino e segue para a cascata, que decide. "
         "Hipóteses seguem E; `native_ready=false`; controle 674 "
         "intacto."),
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", action="store_true",
                        help="imprime docs/UNIFIED_QUAD_REFINEMENT.md")
    args = parser.parse_args()
    if args.report:
        print(to_markdown())
    else:
        print(json.dumps(refinement_report(), indent=2,
                         ensure_ascii=False))


if __name__ == "__main__":
    main()
