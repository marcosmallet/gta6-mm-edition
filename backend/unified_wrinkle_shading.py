"""Dobra de tecido do marcador unificado: sombreamento periódico.

A estampa real está sobre tecido: dobras do torso produzem
sombreamento **periódico** ao longo de uma direção, que nenhum termo
anterior modela (gradiente linear, radial, blob gaussiano local).
Medido neste ciclo (foto sintética em perspectiva, dobra no espaço
físico do quadrilátero/UV, exposição 0,85, ruído 3): amplitude 0,15
a 6 ciclos/peça já derruba a leitura espacial+radial (RMSE ~9, sem
pronto) e 0,2–0,3 fica em RMSE 12–16 — sem WRONG, mas sem leitura.
Blur, JPEG (qualidade ≥20) e downscale, medidos no mesmo ciclo, não
afetam (mediana nos centros dos patches): a dobra é a degradação
realista que faltava.

Modelo: fator ``1 + a·sen(2πf·d) + b·cos(2πf·d)``, com
``d = x·cosθ + y·senθ`` nas coordenadas do quadrilátero, compondo
multiplicativamente com gradiente+radial (ver
``unified_spatial_shading._wrinkle_basis``). Dados (f, θ) é linear
em (a, b), com penalidade por ``a² + b²``. O problema é achar
(f, θ): a bacia é estreita — errar f por 0,5 ou θ por 15° devolve
RMSE ~10–15 (medido, verdade f=5/θ=30°) — então grade grosseira não
serve. Busca em duas fases:

- triagem barata: grade fina (f de 1 a 7 passo 0,25; θ de 0 a 165°
  passo 15°) ajustando **só** a melhor combinação do espacial+radial
  sem dobra (1 combinação, não 560), com refino local
  (f ±0,25 passo 0,05; θ ±15° passo 3°) em torno do melhor;
- finalistas (até 3, separados em f/θ) rodam a classificação
  completa de 560 combinações com a dobra; o resgate só é aceito se
  ficar pronto, com RMSE ≤60% do sem dobra e amplitude ≥0,05 —
  senão vale o veredito sem dobra, sem marcador inventado. Se a
  melhor combinação sem dobra já tiver a transformação errada, a
  triagem não resgata (limite registrado).

Com (f, θ) verdadeiros o oráculo recupera amplitude ~0,13–0,28 e
RMSE 1,1–3,2 nos casos medidos. Hipóteses seguem E;
``native_ready=false``. Alvo: PPSA38500, 01.002.002, FW 13.60,
entrada 1019, controle 674 intacto, arte sintética.
"""

from __future__ import annotations

import argparse
import json
import math
import random

from . import alpha_observation, observation_session, uv_orientation
from . import unified_gamma as ug
from . import unified_marker as um
from . import unified_spatial_shading as uss

MIN_AMPLITUDE = 0.05
# Mesmo portão de legibilidade da cascata (RESCUE_MIN_RMSE):
# dimensões resolvidas com RMSE alto não são leitura pronta.
READY_MAX_RMSE = 5.0
IMPROVEMENT_RATIO = 0.60
SCREEN_FREQS = tuple(1.0 + 0.25 * i for i in range(25))
SCREEN_ANGLES = tuple(15.0 * i for i in range(12))


class UnifiedWrinkleError(ValueError):
    """Observação/degradação inválida para o termo de dobra."""


def _check(condition, message):
    if not condition:
        raise UnifiedWrinkleError(message)


def _ready(verdict) -> bool:
    dimensions = verdict["dimensions"]
    return bool(
        verdict["best"]["rmse"] <= READY_MAX_RMSE
        and dimensions["transform"]["resolved"]
        and dimensions["alpha"]["resolved"]
        and (dimensions["channel"]["resolved"]
             or verdict.get("channel_family_ambiguity")))


def degrade_wrinkle(observed_by_transform, amplitude=0.0, freq=4.0,
                    angle_deg=0.0, phase=0.7, gx=0.0, gy=0.0, k=0.0,
                    gains=(1.0, 1.0, 1.0), offsets=(0.0, 0.0, 0.0),
                    noise=0.0, seed=1):
    """Degradação sintética: dobra periódica + espacial/radial.

    Fator por patch nas coordenadas físicas do quadrilátero, com
    recorte 0–255 como numa captura.
    """
    _check(isinstance(observed_by_transform, dict)
           and set(observed_by_transform)
           == set(uv_orientation.TRANSFORMS),
           "Observação deve trazer as 8 transformações candidatas.")
    _check(0.0 <= amplitude <= uss.WRINKLE_LIMIT,
           f"amplitude de dobra fora do limite: {amplitude}")
    _check(0.5 <= freq <= 12 and 0 <= angle_deg < 180,
           "freq/ângulo de dobra fora do modelo.")
    a = amplitude * math.cos(phase)
    b = amplitude * math.sin(phase)
    rng = random.Random(seed)
    result = {}
    for transform, observed in observed_by_transform.items():
        positions = uss._positions(transform)
        sins, coss = uss._wrinkle_basis(positions, freq, angle_deg)
        factors = uss._factors(positions, gx, gy, k,
                               wrinkle=(sins, coss),
                               wrinkle_a=a, wrinkle_b=b)
        result[transform] = {}
        index = 0
        for group, patches in observed.items():
            result[transform][group] = {}
            for name, rgb in patches.items():
                factor = factors[index]
                index += 1
                values = []
                for c in range(3):
                    value = rgb[c] * factor * gains[c] + offsets[c]
                    if noise:
                        value += rng.gauss(0.0, noise)
                    values.append(min(255.0, max(0.0, value)))
                result[transform][group][name] = values
    return result


def _screen_one(observed_by_transform, plain, freq, angle_deg,
                channel=None, alpha=None):
    """RMSE de uma combinação reajustada com a dobra (triagem)."""
    best = plain["best"]
    channel = channel or best["channel"]
    alpha = alpha or best["alpha"]
    transform = best["transform"]
    flat = um._validate_observed(observed_by_transform[transform])
    positions = uss._positions(transform)
    sins, coss = uss._wrinkle_basis(positions, freq, angle_deg)
    basis = (sins, coss, (freq, angle_deg))
    sources = [rgba for _group, _name, _box, rgba in um.REGIONS]
    samples = [(um.apply_channel(channel, rgba[:3]), rgba[3])
               for rgba in sources]
    if alpha == "alpha_blend_linear":
        _srgb_rmse, srgb_fit = uss._fit_spatial_affine(
            samples, flat, "alpha_blend_srgb", positions, True,
            wrinkle=basis)
        rmse, fit = uss._fit_spatial_blend_linear(
            samples, flat, positions, srgb_fit, True, wrinkle=basis)
        return rmse, fit
    return uss._fit_spatial_affine(
        samples, flat, alpha, positions, True,
        wrinkle=basis)


def screen_wrinkle(observed_by_transform, plain) -> list:
    """Grade fina (f, θ) na melhor combinação + refino local.

    Devolve finalistas ``[(rmse_triagem, freq, ângulo), ...]``
    separados (Δf ≥0,5 ou Δθ ≥30°), melhor primeiro.
    """
    scored = []
    for freq in SCREEN_FREQS:
        for angle in SCREEN_ANGLES:
            rmse, _fit = _screen_one(observed_by_transform, plain,
                                     freq, angle)
            scored.append((rmse, freq, angle))
    scored.sort()
    # Triagens bem-sucedidas ficam em RMSE ~2–3; acima de 4 a
    # bacia provavelmente não foi achada nesta combinação.
    if scored[0][0] > 4.0:
        # A melhor combinação sem dobra pode já vir com o alfa
        # errado (medido: dobra 0,15 f6 lê premultiplied e a
        # triagem nessa combinação não acha a bacia, RMSE ~8,7,
        # enquanto o oráculo em (6, 0°) fica em 1,9). Expande a
        # triagem para todas as hipóteses de alfa no mesmo canal/
        # transformação; o veredito continua sendo o da
        # classificação completa nos finalistas.
        for alpha in alpha_observation.HYPOTHESES:
            if alpha == plain["best"]["alpha"]:
                continue
            for freq in SCREEN_FREQS:
                for angle in SCREEN_ANGLES:
                    rmse, _fit = _screen_one(
                        observed_by_transform, plain, freq, angle,
                        alpha=alpha)
                    scored.append((rmse, freq, angle))
        scored.sort()
    _rmse, best_freq, best_angle = scored[0]
    refined = []
    for step_f in range(-5, 6):
        freq = round(best_freq + 0.05 * step_f, 3)
        if freq < 0.5:
            continue
        for step_a in range(-5, 6):
            angle = (best_angle + 3.0 * step_a) % 180
            rmse, _fit = _screen_one(observed_by_transform, plain,
                                     freq, angle)
            refined.append((rmse, freq, angle))
    pool = sorted(scored + refined)
    finalists = []
    for rmse, freq, angle in pool:
        if all(abs(freq - f) >= 0.5
               or min(abs(angle - a), 180 - abs(angle - a)) >= 30
               for _r, f, a in finalists):
            finalists.append((rmse, freq, angle))
        if len(finalists) >= 3:
            break
    return finalists


def classify_by_transform_wrinkle(observed_by_transform,
                                  plain=None) -> dict:
    """Espacial+radial; se não pronto, resgate por dobra periódica.

    ``plain`` permite reaproveitar o veredito radial já calculado
    (a cascata de ``unified_session`` o tem em mãos); sem ele, o
    radial é calculado aqui.
    """
    if plain is None:
        plain = uss.classify_by_transform(observed_by_transform,
                                          radial=True)
    if _ready(plain):
        plain["wrinkle_rescue"] = {"attempted": False,
                                   "reason": "plain_ready"}
        return plain
    finalists = screen_wrinkle(observed_by_transform, plain)
    attempts = []
    best = None
    for screen_rmse, freq, angle in finalists:
        verdict = uss.classify_by_transform(
            observed_by_transform, radial=True, wrinkle=(freq, angle))
        attempts.append({
            "freq": freq, "angle_deg": angle,
            "screen_rmse": round(screen_rmse, 3),
            "rmse": verdict["best"]["rmse"],
            "ready": _ready(verdict),
            "amplitude": verdict["fit"]["wrinkle_amplitude"],
        })
        if best is None or verdict["best"]["rmse"] < \
                best["best"]["rmse"]:
            best = verdict
    accepted = bool(
        best is not None and _ready(best)
        and best["best"]["rmse"]
        <= IMPROVEMENT_RATIO * plain["best"]["rmse"]
        and best["fit"]["wrinkle_amplitude"] >= MIN_AMPLITUDE)
    rescue = {
        "attempted": True,
        "plain_rmse": plain["best"]["rmse"],
        "finalists": attempts,
        "accepted": accepted,
        "screened": len(SCREEN_FREQS) * len(SCREEN_ANGLES),
    }
    if accepted:
        best["wrinkle_rescue"] = rescue
        best["method"] = "spatial_radial_wrinkle_rescue"
        return best
    plain["wrinkle_rescue"] = rescue
    return plain


# Grade grosseira de ln(gamma) da triagem conjunta dobra+gamma:
# passo 0,2 basta porque, medido, errar o gamma por 0,1 em ln ainda
# deixa a bacia (f, θ) em RMSE ~2,2–3,1 contra ≥4,4 do gamma
# vizinho distinto e ~10+ sem correção; o refino fecha o resto.
GAMMA_SCREEN_LOG_GRID = (-0.6, -0.4, -0.2, 0.2, 0.4, 0.6)


def _gamma_screen_score(observed_by_transform, plain, log_gamma,
                        freq, angle_deg, alpha):
    corrected = ug.apply_gamma(observed_by_transform,
                               math.exp(-log_gamma))
    rmse, _fit = _screen_one(corrected, plain, freq, angle_deg,
                             alpha=alpha)
    return rmse + ug.GAMMA_PENALTY * abs(log_gamma), rmse


def screen_wrinkle_gamma(observed_by_transform, plain) -> list:
    """Triagem conjunta (gamma, f, θ) na melhor combinação radial.

    O RMSE radial em função do gamma é plano sob dobra (medido:
    mínimo no gamma errado, com o alfa trocado compensando), então
    gamma e dobra têm de ser triados juntos. Alfas triados: o da
    melhor combinação radial mais o par blend sRGB/linear, que é o
    que o gamma confunde. Devolve finalistas refinados
    ``[(score, rmse_triagem, ln_gamma, freq, ângulo, alfa), ...]``
    separados em ln(gamma), melhor primeiro; score inclui a
    penalidade de gamma de ``unified_gamma``.
    """
    alphas = list(dict.fromkeys(
        [plain["best"]["alpha"], "alpha_blend_srgb",
         "alpha_blend_linear"]))
    scored = []
    for log_gamma in GAMMA_SCREEN_LOG_GRID:
        corrected = ug.apply_gamma(observed_by_transform,
                                   math.exp(-log_gamma))
        for alpha in alphas:
            for freq in SCREEN_FREQS:
                for angle in SCREEN_ANGLES:
                    rmse, _fit = _screen_one(
                        corrected, plain, freq, angle, alpha=alpha)
                    scored.append((
                        rmse + ug.GAMMA_PENALTY * abs(log_gamma),
                        rmse, log_gamma, freq, angle, alpha))
    scored.sort()
    # Refino do vencedor: gamma ±0,1 (passo 0,05), depois (f, θ)
    # local no gamma refinado, depois gamma ±0,025.
    _score, _rmse, log_gamma, freq, angle, alpha = scored[0]
    for delta in (-0.1, -0.05, 0.05, 0.1):
        candidate = _gamma_screen_score(
            observed_by_transform, plain, log_gamma + delta,
            freq, angle, alpha)
        scored.append((candidate[0], candidate[1],
                       round(log_gamma + delta, 4), freq, angle,
                       alpha))
    scored.sort()
    _score, _rmse, log_gamma, freq, angle, alpha = scored[0]
    corrected = ug.apply_gamma(observed_by_transform,
                               math.exp(-log_gamma))
    for step_f in range(-5, 6):
        cand_freq = round(freq + 0.05 * step_f, 3)
        if cand_freq < 0.5:
            continue
        for step_a in range(-5, 6):
            cand_angle = (angle + 3.0 * step_a) % 180
            rmse, _fit = _screen_one(corrected, plain, cand_freq,
                                     cand_angle, alpha=alpha)
            scored.append((
                rmse + ug.GAMMA_PENALTY * abs(log_gamma), rmse,
                log_gamma, cand_freq, cand_angle, alpha))
    scored.sort()
    _score, _rmse, log_gamma, freq, angle, alpha = scored[0]
    for delta in (-0.025, 0.025):
        candidate = _gamma_screen_score(
            observed_by_transform, plain, log_gamma + delta,
            freq, angle, alpha)
        scored.append((candidate[0], candidate[1],
                       round(log_gamma + delta, 4), freq, angle,
                       alpha))
    scored.sort()
    finalists = []
    for row in scored:
        if all(abs(row[2] - kept[2]) > 0.15
               for kept in finalists):
            finalists.append(row)
        if len(finalists) >= 2:
            break
    return finalists


def _original_saturated_fraction(observed_by_transform, transform):
    flat = um._validate_observed(observed_by_transform[transform])
    values = [c for rgb in flat for c in rgb]
    return (sum(1 for c in values if c >= uss.SATURATION_LEVEL)
            / len(values))


def classify_by_transform_wrinkle_gamma(observed_by_transform,
                                        plain=None,
                                        wrinkle_verdict=None) -> dict:
    """Dobra; se recusar, resgate conjunto dobra+gamma.

    Foto real de tecido vem com gamma de captura junto: medido no
    ciclo anterior, dobra+gamma 0,5–1,3 recusava no resgate de
    dobra e escalava ao conjunto (sem termo de dobra, minutos).
    Aqui a triagem conjunta (gamma, f, θ) roda só depois que o
    resgate sem gamma recusa, e a classificação completa roda na
    observação corrigida pelo gamma finalista. Aceitação: pronto,
    RMSE ≤60% do radial, amplitude ≥0,05, score penalizado
    (RMSE + penalidade·|ln gamma|) ≤5 e saturação da observação
    **original** ≤10% — senão vale o veredito sem resgate, sem
    gamma nem marcador inventados. Limite herdado: se a melhor
    combinação radial já tiver a transformação errada, a triagem
    não resgata. ``wrinkle_verdict`` reaproveita o veredito do
    estágio de dobra já calculado (a cascata de
    ``unified_session`` o tem em mãos), sem repetir a triagem.
    """
    if wrinkle_verdict is not None:
        verdict = wrinkle_verdict
    else:
        verdict = classify_by_transform_wrinkle(
            observed_by_transform, plain=plain)
    if verdict.get("wrinkle_rescue", {}).get("accepted"):
        verdict["wrinkle_gamma_rescue"] = {
            "attempted": False, "reason": "wrinkle_accepted"}
        return verdict
    plain = verdict
    if _ready(plain):
        plain["wrinkle_gamma_rescue"] = {
            "attempted": False, "reason": "plain_ready"}
        return plain
    finalists = screen_wrinkle_gamma(observed_by_transform, plain)
    attempts = []
    best = None
    best_score = None
    for score, screen_rmse, log_gamma, freq, angle, alpha in \
            finalists:
        corrected = ug.apply_gamma(observed_by_transform,
                                   math.exp(-log_gamma))
        candidate = uss.classify_by_transform(
            corrected, radial=True, wrinkle=(freq, angle))
        candidate_score = (candidate["best"]["rmse"]
                           + ug.GAMMA_PENALTY * abs(log_gamma))
        attempts.append({
            "gamma": round(math.exp(log_gamma), 4),
            "freq": freq, "angle_deg": angle,
            "screen_alpha": alpha,
            "screen_rmse": round(screen_rmse, 3),
            "rmse": candidate["best"]["rmse"],
            "score": round(candidate_score, 3),
            "ready": _ready(candidate),
            "amplitude": candidate["fit"]["wrinkle_amplitude"],
        })
        if best is None or candidate_score < best_score:
            best, best_score = candidate, candidate_score
            best_log_gamma = log_gamma
    saturated_original = _original_saturated_fraction(
        observed_by_transform, best["best"]["transform"])
    accepted = bool(
        _ready(best)
        and best["best"]["rmse"]
        <= IMPROVEMENT_RATIO * plain["best"]["rmse"]
        and best["fit"]["wrinkle_amplitude"] >= MIN_AMPLITUDE
        and best_score <= READY_MAX_RMSE
        and saturated_original <= uss.MAX_SATURATED_FRACTION)
    rescue = {
        "attempted": True,
        "plain_rmse": plain["best"]["rmse"],
        "finalists": attempts,
        "accepted": accepted,
        "screened": (len(GAMMA_SCREEN_LOG_GRID)
                     * len(SCREEN_FREQS) * len(SCREEN_ANGLES)),
    }
    if accepted:
        best["wrinkle_rescue"] = plain["wrinkle_rescue"]
        best["wrinkle_gamma_rescue"] = rescue
        best["gamma_estimate"] = round(math.exp(best_log_gamma), 4)
        best["saturated_fraction_original"] = round(
            saturated_original, 3)
        best["method"] = "spatial_radial_wrinkle_gamma_rescue"
        return best
    plain["wrinkle_gamma_rescue"] = rescue
    return plain


def classify_photo(image, quad) -> dict:
    """Amostragem em perspectiva + espacial/radial/dobra."""
    observed = {t: um.sample_unified(image, quad, t)
                for t in uv_orientation.TRANSFORMS}
    verdict = classify_by_transform_wrinkle(observed)
    verdict["method"] = "perspective_" + verdict.get(
        "method", "spatial_radial")
    return verdict


def evaluate_photo(image, quad, provenance) -> dict:
    """Sessão de uma foto só, robusta a dobra, c/ proveniência."""
    problems = observation_session.validate_provenance(provenance)
    verdict = classify_photo(image, quad)
    if problems:
        session_verdict = "blocked_provenance"
    elif verdict["verdict"] == "incompatible":
        session_verdict = "incompatible"
    elif _ready(verdict):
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


HARNESS_TRUTHS = (
    ("identity", "slot4_direct_rgb", "alpha_blend_srgb"),
    ("rot90_cw", "perm_grb", "alpha_blend_linear"),
    ("flip_top_bottom", "grayscale_luma", "alpha_ignored"),
)
HARNESS_CASES = (
    ("limpo", {}),
    ("dobra_0.15_f6", {"amplitude": 0.15, "freq": 6.0,
                       "angle_deg": 0.0, "noise": 2.0}),
    ("dobra_0.2_f5_30graus", {"amplitude": 0.2, "freq": 5.0,
                              "angle_deg": 30.0, "noise": 2.0}),
    ("dobra_0.25_f3_90graus", {"amplitude": 0.25, "freq": 3.0,
                               "angle_deg": 90.0, "noise": 2.0}),
    ("dobra_0.2_f4_45+gradiente", {"amplitude": 0.2, "freq": 4.0,
                                   "angle_deg": 45.0, "gx": 0.4,
                                   "gy": -0.3, "k": 0.5,
                                   "noise": 2.0}),
)


def wrinkle_report() -> dict:
    """Arnês: verdades × dobras, sem/com resgate."""
    rows = []
    for truth in HARNESS_TRUTHS:
        simulated = um.simulate_by_transform(*truth)
        for name, kwargs in HARNESS_CASES:
            observed = degrade_wrinkle(simulated, **kwargs)
            plain = uss.classify_by_transform(observed, radial=True)
            verdict = classify_by_transform_wrinkle(observed)
            judged = uss._judge(truth, verdict)
            rows.append({
                "truth": list(truth),
                "case": name,
                "plain_rmse": plain["best"]["rmse"],
                "plain_ready": _ready(plain),
                "rmse": verdict["best"]["rmse"],
                "ready": _ready(verdict),
                "judged": judged,
                "wrinkle": verdict["fit"].get("wrinkle"),
                "amplitude": verdict["fit"].get(
                    "wrinkle_amplitude"),
            })
    return {
        "target": um.TARGET,
        "rows": rows,
        "ready_plain": sum(r["plain_ready"] for r in rows),
        "ready_after": sum(r["ready"] for r in rows),
        "wrong": sum(1 for r in rows
                     if "WRONG" in r["judged"].values()),
        "evidence": "D",
        "native_ready": False,
    }


GAMMA_HARNESS_GAMMAS = (0.65, 1.3)


def wrinkle_gamma_report() -> dict:
    """Arnês dobra+gamma: verdades × gammas, resgate conjunto."""
    rows = []
    for truth in HARNESS_TRUTHS:
        simulated = um.simulate_by_transform(*truth)
        for gamma in GAMMA_HARNESS_GAMMAS:
            observed = ug.apply_gamma(
                degrade_wrinkle(simulated, amplitude=0.2, freq=5.0,
                                angle_deg=30.0, noise=2.0),
                gamma)
            verdict = classify_by_transform_wrinkle_gamma(observed)
            judged = uss._judge(truth, verdict)
            rows.append({
                "truth": list(truth),
                "gamma": gamma,
                "gamma_estimate": verdict.get("gamma_estimate"),
                "rmse": verdict["best"]["rmse"],
                "ready": _ready(verdict),
                "accepted": verdict["wrinkle_gamma_rescue"]
                ["accepted"],
                "judged": judged,
            })
    return {
        "target": um.TARGET,
        "rows": rows,
        "ready_after": sum(r["ready"] for r in rows),
        "wrong": sum(1 for r in rows
                     if "WRONG" in r["judged"].values()),
        "evidence": "D",
        "native_ready": False,
    }


def to_markdown(report=None, gamma_report=None) -> str:
    report = report or wrinkle_report()
    gamma_report = gamma_report or wrinkle_gamma_report()
    lines = [
        "# Dobra de tecido do marcador unificado",
        "",
        ("Dobras do tecido produzem sombreamento periódico ao longo "
         "de uma direção — degradação realista que gradiente, radial "
         "e blob local não modelam (blur/JPEG/downscale, medidos, "
         "não afetam a mediana nos centros). Modelo: fator "
         "`1 + a·sen(2πf·d) + b·cos(2πf·d)` compondo "
         "multiplicativamente com gradiente+radial, penalidade por "
         "`a² + b²`. A bacia em (f, θ) é estreita (errar f por 0,5 "
         "ou θ por 15° devolve RMSE ~10–15), então a busca tria uma "
         "grade fina (f 1–7 passo 0,25; θ passo 15°, com refino "
         "local) só na melhor combinação sem dobra e roda a "
         "classificação completa nos finalistas; o resgate exige "
         "pronto, RMSE ≤60% do sem dobra e amplitude ≥0,05, senão "
         "vale o veredito sem dobra."),
        "",
        (f"Arnês sintético (3 verdades × 5 casos, nível de "
         f"observação): prontos sem resgate "
         f"{report['ready_plain']}/{len(report['rows'])}, com "
         f"resgate {report['ready_after']}/{len(report['rows'])}, "
         f"WRONG {report['wrong']}."),
        "",
        ("| Verdade | Caso | Sem dobra (RMSE) | Com resgate (RMSE) "
         "| f/θ ajustados | Amplitude |"),
        "|---|---|---|---|---|---|",
    ]
    for row in report["rows"]:
        wrinkle = row["wrinkle"]
        fitted = (f"{wrinkle[0]}/{wrinkle[1]}°" if wrinkle else "—")
        lines.append(
            f"| {'/'.join(row['truth'])} | {row['case']} "
            f"| {row['plain_rmse']} | {row['rmse']} "
            f"| {fitted} | {row['amplitude']} |")
    lines += [
        "",
        "## Dobra + gamma de captura (resgate conjunto)",
        "",
        ("Foto de tecido vem com gamma junto, e dobra+gamma "
         "recusava no resgate acima. O RMSE radial em função do "
         "gamma é plano sob dobra (mínimo no gamma errado, alfa "
         "trocado compensando), então (gamma, f, θ) são triados "
         "juntos: grade grosseira de ln(gamma) ±0,2–0,6 passo 0,2 "
         "× grade fina (f, θ) nos alfas plausíveis (o da melhor "
         "combinação radial + par blend sRGB/linear), refino de "
         "gamma e (f, θ), classificação completa na observação "
         "corrigida. Aceitação exige pronto, RMSE ≤60% do radial, "
         "amplitude ≥0,05, score penalizado por |ln gamma| ≤5 e "
         "saturação da observação original ≤10%."),
        "",
        (f"Arnês sintético (3 verdades × gamma "
         f"{'/'.join(str(g) for g in GAMMA_HARNESS_GAMMAS)}, "
         f"dobra 0,2 f5/30°): prontos com resgate conjunto "
         f"{gamma_report['ready_after']}/"
         f"{len(gamma_report['rows'])}, WRONG "
         f"{gamma_report['wrong']}."),
        "",
        "| Verdade | Gamma | Gamma estimado | RMSE | Aceito |",
        "|---|---|---|---|---|",
    ]
    for row in gamma_report["rows"]:
        lines.append(
            f"| {'/'.join(row['truth'])} | {row['gamma']} "
            f"| {row['gamma_estimate']} | {row['rmse']} "
            f"| {row['accepted']} |")
    lines += [
        "",
        ("Limite: se a melhor combinação sem dobra já tiver a "
         "transformação errada, a triagem não resgata. Hipóteses "
         "seguem E; `native_ready=false`; controle 674 intacto."),
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", action="store_true",
                        help="imprime docs/UNIFIED_WRINKLE.md")
    args = parser.parse_args()
    if args.report:
        print(to_markdown())
    else:
        print(json.dumps(wrinkle_report(), indent=2,
                         ensure_ascii=False))


if __name__ == "__main__":
    main()
