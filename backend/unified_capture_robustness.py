"""Robustez de captura do marcador unificado: ganho/offset por canal.

O classificador de ``unified_marker`` ajusta um sombreamento escalar —
uma foto real, porém, passa por balanço de branco (ganho por canal) e
nível de preto (offset por canal) da câmera. Medido neste ciclo
(arnês sintético): ganhos (1,15; 1,0; 0,82) já fazem o RGB direto ser
lido como tint, deixam o alfa sem resolução num caso e levam o RMSE a
9–17, perto do limiar de recusa (20); ganhos mais fortes recusariam ou
inventariam. Gamma de captura (0,85–1,18) e offset escalar, ao
contrário, já eram tolerados (RMSE < 9, dimensões resolvidas).

Este módulo classifica as mesmas 560 combinações ajustando, por
combinação, ganho e offset **por canal** sobre o compósito
(canal → alfa sobre a base → ganho/offset da câmera):

- hipóteses de alfa lineares: reparametrização exata
  ``obs_c = A_c·p·chan_c + B_c·q + o_c`` (``B_c = A_c·base_c``),
  mínimos quadrados por canal;
- ``alpha_blend_linear``: alternância ganho/offset × base, iniciada
  no ajuste afim do blend sRGB;
- portões de plausibilidade do ajuste (ganho positivo, razão entre
  ganhos ≤ 2,2, |offset| ≤ 40, base em faixa): ajuste implausível
  recebe penalidade fixa no escore em vez de vencer por degenerescência
  (ex.: ganho negativo imitando permutação);
- gamma **não** é ajustado de propósito: uma curva livre imitaria a
  diferença blend sRGB × linear e destruiria a discriminação do alfa.
  A tolerância a gamma é medida, não modelada.

Degenerescências honestas sob ganho por canal livre (medidas, RMSE 0
nos dois lados): direto × tint (família já conhecida) e
``grayscale_luma`` × ``red_mask_tinted`` (ambos posto 1: um escalar por
patch recolore os três canais). Nessas famílias o canal fica
``ambiguous`` dentro da família; transformação e alfa seguem
resolvidos pelas margens por dimensão.

Evidência da ferramenta: D (local, sintética). Hipóteses seguem E;
``native_ready=false``. Alvo: PPSA38500, 01.002.002, FW 13.60,
entrada 1019, controle 674 intacto, arte sintética.
"""

from __future__ import annotations

import argparse
import json
import math
import random
from pathlib import Path

from . import (
    alpha_observation,
    channel_observation,
    observation_session,
    uv_orientation,
)
from . import unified_marker as um

MAX_RMSE = um.MAX_RMSE
MIN_MARGIN = um.MIN_MARGIN
MIN_DYNAMIC_RANGE = um.MIN_DYNAMIC_RANGE
GAIN_RANGE = (0.05, 2.5)
MAX_GAIN_RATIO = 2.2
MAX_OFFSET = 40.0
BASE_RANGE = (-15.0, 270.0)
INVALID_FIT_PENALTY = 50.0
DIRECT_TINT_FAMILY = um.DIRECT_TINT_FAMILY
MONO_FAMILY = frozenset({"grayscale_luma", "red_mask_tinted"})
CHANNEL_FAMILIES = {
    "direct_tint": DIRECT_TINT_FAMILY,
    "mono": MONO_FAMILY,
}


class UnifiedCaptureError(ValueError):
    """Observação inválida para o classificador robusto."""


def _check(condition, message):
    if not condition:
        raise UnifiedCaptureError(message)


def _solve(matrix, vector):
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


def _least_squares(rows, ys):
    n = len(rows[0])
    matrix = [[sum(row[i] * row[j] for row in rows)
               + (1e-9 if i == j else 0.0) for j in range(n)]
              for i in range(n)]
    vector = [sum(row[i] * y for row, y in zip(rows, ys, strict=True))
              for i in range(n)]
    return _solve(matrix, vector)


def _fit_valid(gains, offsets, base):
    if any(not GAIN_RANGE[0] <= g <= GAIN_RANGE[1] for g in gains):
        return False
    if max(gains) / min(gains) > MAX_GAIN_RATIO:
        return False
    if any(abs(o) > MAX_OFFSET for o in offsets):
        return False
    return base is None or all(
        BASE_RANGE[0] <= b <= BASE_RANGE[1] for b in base)


def _score(rmse, gains, offsets, base):
    valid = _fit_valid(gains, offsets, base)
    fit = {
        "gains": [round(g, 4) for g in gains],
        "offsets": [round(o, 2) for o in offsets],
        "fitted_base": ([round(b, 1) for b in base]
                        if base is not None else None),
        "fit_valid": valid,
    }
    return (rmse if valid else rmse + INVALID_FIT_PENALTY), fit


def _fit_affine(samples, observed, alpha_hypothesis):
    """Ajuste afim por canal p/ alfa linear: obs = A·p·chan + B·q + o."""
    weights = [um._alpha_weights(alpha_hypothesis, alpha)
               for _chan, alpha in samples]
    gains, offsets, base = [], [], []
    squared = 0.0
    base_identified = max(q for _p, q in weights) > 1e-9
    for c in range(3):
        rows = [[p * chan[c], q, 1.0]
                for (chan, _a), (p, q) in zip(samples, weights,
                                              strict=True)]
        ys = [obs[c] for obs in observed]
        a_coef, b_coef, offset = _least_squares(rows, ys)
        gains.append(a_coef)
        offsets.append(offset)
        base.append(b_coef / a_coef if a_coef else 0.0)
        squared += sum(
            (a_coef * row[0] + b_coef * row[1] + offset - y) ** 2
            for row, y in zip(rows, ys, strict=True))
    rmse = math.sqrt(squared / (3 * len(observed)))
    return _score(rmse, gains, offsets,
                  base if base_identified else None)


def _fit_blend_linear_affine(samples, observed, init):
    """Blend em luz linear com ganho/offset por canal (alternância)."""
    gains = [float(g) for g in init["gains"]]
    offsets = [float(o) for o in init["offsets"]]
    base = [min(254.0, max(1.0, float(b)))
            for b in (init["fitted_base"] or (160.0, 160.0, 160.0))]
    decoded = [[alpha_observation._srgb_decode(chan[c])
                for c in range(3)] for chan, _a in samples]
    fractions = [alpha / 255 for _chan, alpha in samples]

    def unit(index, c, base_value):
        x = fractions[index]
        return alpha_observation._srgb_encode(
            x * decoded[index][c]
            + (1 - x) * alpha_observation._srgb_decode(base_value))

    for _round in range(6):
        for c in range(3):
            rows = [[unit(i, c, base[c]), 1.0]
                    for i in range(len(observed))]
            gains[c], offsets[c] = _least_squares(
                rows, [obs[c] for obs in observed])
        for c in range(3):
            def error(candidate, c=c):
                return sum(
                    (gains[c] * unit(i, c, candidate) + offsets[c]
                     - observed[i][c]) ** 2
                    for i in range(len(observed)))

            for _step in range(4):
                current = base[c]
                f0 = error(current)
                plus, minus = min(255.0, current + 1.0), max(0.0,
                                                             current - 1.0)
                f_plus, f_minus = error(plus), error(minus)
                gradient = (f_plus - f_minus) / max(plus - minus, 1e-9)
                curvature = f_plus - 2 * f0 + f_minus
                if curvature <= 1e-9:
                    break
                move = min(32.0, max(-32.0, -gradient / curvature))
                base[c] = min(255.0, max(0.0, current + move))
                if abs(move) < 0.01:
                    break
    squared = sum(
        (gains[c] * unit(i, c, base[c]) + offsets[c] - observed[i][c]) ** 2
        for i in range(len(observed)) for c in range(3))
    rmse = math.sqrt(squared / (3 * len(observed)))
    return _score(rmse, gains, offsets, base)


def classify_by_transform(observed_by_transform) -> dict:
    """560 combinações com ganho/offset por canal; recusa honesta."""
    _check(isinstance(observed_by_transform, dict)
           and set(observed_by_transform)
           == set(uv_orientation.TRANSFORMS),
           "Observação deve trazer as 8 transformações candidatas.")
    flats = {t: um._validate_observed(observed_by_transform[t])
             for t in uv_orientation.TRANSFORMS}
    sources = [rgba for _g, _n, _box, rgba in um.REGIONS]
    scores = []
    for transform in uv_orientation.TRANSFORMS:
        flat = flats[transform]
        for channel_hypothesis in channel_observation.HYPOTHESES:
            samples = [(um.apply_channel(channel_hypothesis, rgba[:3]),
                        rgba[3]) for rgba in sources]
            srgb_fit = None
            for alpha_hypothesis in alpha_observation.HYPOTHESES:
                if alpha_hypothesis == "alpha_blend_linear":
                    rmse, fit = _fit_blend_linear_affine(
                        samples, flat, srgb_fit)
                else:
                    rmse, fit = _fit_affine(samples, flat, alpha_hypothesis)
                    if alpha_hypothesis == "alpha_blend_srgb":
                        srgb_fit = fit
                scores.append({
                    "transform": transform,
                    "channel": channel_hypothesis,
                    "alpha": alpha_hypothesis,
                    "rmse": round(rmse, 3),
                    "fit": fit,
                })
    scores.sort(key=lambda s: (s["rmse"], s["transform"], s["channel"],
                               s["alpha"]))
    best, second = scores[0], scores[1]
    margin = round(second["rmse"] - best["rmse"], 3)
    candidates = [s for s in scores if s["rmse"] - best["rmse"] < MIN_MARGIN]
    dynamic_range = (max(c for flat in flats.values() for rgb in flat
                         for c in rgb)
                     - min(c for flat in flats.values() for rgb in flat
                           for c in rgb))
    if best["rmse"] > MAX_RMSE or dynamic_range < MIN_DYNAMIC_RANGE:
        verdict = "incompatible"
    elif margin < MIN_MARGIN:
        verdict = "ambiguous"
    else:
        verdict = "classified"
    dimensions = {}
    for dimension in ("transform", "channel", "alpha"):
        rival = next(s for s in scores if s[dimension] != best[dimension])
        dimension_margin = round(rival["rmse"] - best["rmse"], 3)
        dimensions[dimension] = {
            "value": best[dimension] if verdict != "incompatible" else None,
            "margin": dimension_margin,
            "resolved": (verdict != "incompatible"
                         and dimension_margin >= MIN_MARGIN),
            "nearest_rival": rival[dimension],
        }
    family_name = next(
        (name for name, family in CHANNEL_FAMILIES.items()
         if best["channel"] in family), None)
    family_only = (
        verdict == "ambiguous" and family_name is not None
        and all(s["transform"] == best["transform"]
                and s["alpha"] == best["alpha"]
                and s["channel"] in CHANNEL_FAMILIES[family_name]
                for s in candidates))
    return {
        "target": um.TARGET,
        "slot": 4,
        "control_entry_untouched": 674,
        "verdict": verdict,
        "combination": ({k: best[k]
                         for k in ("transform", "channel", "alpha")}
                        if verdict == "classified" else None),
        "best": {k: best[k]
                 for k in ("transform", "channel", "alpha", "rmse")},
        "candidates": [{k: s[k]
                        for k in ("transform", "channel", "alpha", "rmse")}
                       for s in candidates]
        if verdict == "ambiguous" else [],
        "margin": margin,
        "dimensions": dimensions,
        "channel_family_ambiguity": family_only,
        "channel_family": family_name if family_only else None,
        "dynamic_range": round(dynamic_range, 3),
        "fit": best["fit"],
        "combinations_scored": len(scores),
        "method": "per_channel_affine",
        "evidence": "D",
        "native_ready": False,
        "note": ("Hipóteses seguem E: classificar não eleva evidência "
                 "sem a fonte registrada da observação. Pipeline "
                 "assumido: canal → alfa sobre a base → ganho/offset "
                 "por canal da captura; gamma não é ajustado."),
    }


def classify_photo(image, quad) -> dict:
    """Amostragem em perspectiva (8 candidatas) + classificação robusta."""
    observed = {t: um.sample_unified(image, quad, t)
                for t in uv_orientation.TRANSFORMS}
    verdict = classify_by_transform(observed)
    verdict["method"] = "perspective_per_channel_affine"
    return verdict


def evaluate_photo(image, quad, provenance) -> dict:
    """Sessão de uma foto só, robusta a balanço de branco, c/ proveniência."""
    problems = observation_session.validate_provenance(provenance)
    verdict = classify_photo(image, quad)
    if problems:
        session_verdict = "blocked_provenance"
    elif verdict["verdict"] == "incompatible":
        session_verdict = "incompatible"
    elif (verdict["dimensions"]["transform"]["resolved"]
          and verdict["dimensions"]["alpha"]["resolved"]
          and (verdict["dimensions"]["channel"]["resolved"]
               or verdict["channel_family_ambiguity"])):
        session_verdict = "ready_for_review"
    else:
        session_verdict = "inconclusive"
    return {
        "target": um.TARGET,
        "verdict": session_verdict,
        "provenance_problems": problems,
        "classification": verdict,
        "sampling": {"method": "perspective_median",
                     "quad": [list(point) for point in quad]},
        "evidence": "D",
        "native_ready": False,
        "note": ("Nenhum veredito eleva evidência sem fonte registrada "
                 "e revisão humana."),
    }


def degrade(observed_by_transform, gains=(1.0, 1.0, 1.0), gamma=1.0,
            offsets=(0.0, 0.0, 0.0), noise=0.0, seed=1):
    """Degradação de captura sintética sobre cores amostradas."""
    rng = random.Random(seed)
    result = {}
    for transform, observed in observed_by_transform.items():
        result[transform] = {}
        for group, patches in observed.items():
            result[transform][group] = {}
            for name, rgb in patches.items():
                values = []
                for c in range(3):
                    value = min(255.0, rgb[c] * gains[c])
                    value = 255.0 * (max(value, 0.0) / 255.0) ** gamma
                    value += offsets[c]
                    if noise:
                        value += rng.gauss(0.0, noise)
                    values.append(min(255.0, max(0.0, value)))
                result[transform][group][name] = values
    return result


HARNESS_CASES = (
    ("identity", "slot4_direct_rgb", "alpha_blend_srgb"),
    ("rot90_cw", "perm_grb", "alpha_blend_linear"),
    ("flip_left_right", "red_mask_tinted", "alpha_ignored"),
    ("rot180", "grayscale_luma", "alpha_inverted_blend"),
    ("transpose", "slot4_direct_rgb", "alpha_cutout_half"),
    ("identity", "color_tint_multiply_argb", "alpha_blend_srgb"),
    ("rot90_ccw", "perm_bgr", "alpha_premultiplied"),
)
HARNESS_SCENARIOS = {
    "limpo": {},
    "balanco_branco": {"gains": (1.15, 1.0, 0.82)},
    "balanco_forte": {"gains": (1.3, 0.9, 0.7)},
    "balanco_offset": {"gains": (1.12, 1.0, 0.85),
                       "offsets": (10.0, -6.0, 14.0)},
    "balanco_gamma_ruido": {"gains": (1.12, 1.0, 0.85), "gamma": 0.9,
                            "noise": 3.0},
    "gamma_085": {"gamma": 0.85},
}


def _harness_counts(classify, kwargs):
    counts = {"transform": 0, "alpha": 0, "channel_or_family": 0,
              "best_rmse_max": 0.0}
    for truth in HARNESS_CASES:
        observed = degrade(um.simulate_by_transform(*truth), **kwargs)
        verdict = classify(observed)
        best = verdict["best"]
        counts["best_rmse_max"] = max(counts["best_rmse_max"], best["rmse"])
        if (verdict["dimensions"]["transform"]["resolved"]
                and best["transform"] == truth[0]):
            counts["transform"] += 1
        if (verdict["dimensions"]["alpha"]["resolved"]
                and best["alpha"] == truth[2]):
            counts["alpha"] += 1
        family = next((f for f in CHANNEL_FAMILIES.values()
                       if truth[1] in f), frozenset())
        if best["channel"] == truth[1] or (
                verdict.get("channel_family_ambiguity")
                and best["channel"] in family):
            counts["channel_or_family"] += 1
    return counts


def robustness_report() -> dict:
    """Arnês: robusto × escalar, mesmos casos/cenários sintéticos."""
    scenarios = {}
    for name, kwargs in HARNESS_SCENARIOS.items():
        scenarios[name] = {
            "robust": _harness_counts(classify_by_transform, kwargs),
            "scalar": _harness_counts(um.classify_by_transform, kwargs),
        }
    return {
        "target": um.TARGET,
        "cases": len(HARNESS_CASES),
        "scenarios": scenarios,
        "evidence": "D",
        "native_ready": False,
    }


def to_markdown(report=None) -> str:
    report = report or robustness_report()
    lines = [
        "# Robustez de captura do marcador unificado (ganho/offset)",
        "",
        ("Evidência D (ferramenta local, arte sintética). O classificador "
        "escalar de `unified_marker` confunde RGB direto com tint sob "
        "balanço de branco e aproxima-se do limiar de recusa; "
        "`backend/unified_capture_robustness.py` ajusta ganho e offset "
        "por canal sobre o compósito nas mesmas 560 combinações, com "
        "portões de plausibilidade. Gamma não é ajustado (imitaria "
        "blend sRGB × linear); a tolerância a ele é medida. "
        "Degenerescências sob ganho livre: direto × tint e "
        "`grayscale_luma` × `red_mask_tinted` — canal ambíguo só dentro "
        "da família, transformação e alfa resolvidos. Hipóteses seguem "
        "E; `native_ready=false`; alvo PPSA38500, 01.002.002, FW 13.60, "
        "entrada 1019, controle 674 intacto."),
        "",
        (f"Arnês sintético: {report['cases']} combinações representativas "
        "por cenário; contagens de transformação/alfa resolvidos e "
        "corretos e canal correto ou ambíguo só na família."),
        "",
        ("| Cenário | Robusto T/A/C | Escalar T/A/C | RMSE máx. robusto "
        "| RMSE máx. escalar |"),
        "|---|---|---|---|---|",
    ]
    for name, data in report["scenarios"].items():
        robust, scalar = data["robust"], data["scalar"]
        lines.append(
            f"| {name} | {robust['transform']}/{robust['alpha']}/"
            f"{robust['channel_or_family']} | {scalar['transform']}/"
            f"{scalar['alpha']}/{scalar['channel_or_family']} | "
            f"{robust['best_rmse_max']:.2f} | "
            f"{scalar['best_rmse_max']:.2f} |")
    lines += [
        "",
        ("Uma foto futura com balanço de branco automático passa a ser "
        "classificável sem assumir ganho igual nos três canais; nenhuma "
        "dimensão é elevada sem a fonte registrada da observação."),
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-doc", action="store_true")
    args = parser.parse_args()
    report = robustness_report()
    if args.write_doc:
        path = (Path(__file__).resolve().parent.parent / "docs"
                / "UNIFIED_CAPTURE_ROBUSTNESS.md")
        path.write_text(to_markdown(report), encoding="utf-8")
        print(f"wrote {path}")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
