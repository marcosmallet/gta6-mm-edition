"""Borda de sombra do marcador unificado: degrau de luz.

A foto real da estampa pode ter metade da peça na sombra — sol
pela janela, sombra do braço ou da parede sobre o torso. Isso é
um **degrau** de iluminação ao longo de uma reta, que nenhum
termo anterior representa (gradiente linear, radial, blob
gaussiano local, dobra periódica). Medido neste ciclo (arnês
sintético no nível de observação, exposição 0,9, ruído 2):
degrau de profundidade 0,3 já deixa o espacial+radial em
RMSE ~10 ambíguo, 0,5 em ~15–20 e 0,7 incompatível — sem
WRONG resolvido, mas sem leitura. Distorção de lente (barril),
medida no mesmo ciclo em foto sintética, só derruba em
k = −0,3 (extremo, e celular já corrige): a borda de sombra é
a degradação realista que faltava.

Modelo: fator ``1 + a·σ((d − offset)/softness)``, com
``d = x·cosθ + y·senθ`` nas coordenadas do quadrilátero,
compondo multiplicativamente com gradiente+radial (ver
``unified_spatial_shading._shadow_basis``). Dados (θ, offset,
softness) é linear em ``a``, com penalidade por ``a²``. A busca
tria (θ passo 15°, offset −0,3–0,3 passo 0,1, suavidade
0,01/0,03/0,08) só na melhor combinação sem sombra — expandindo
para todas as hipóteses de alfa se a triagem não achar bacia,
como na dobra —, refina (θ, offset) e a suavidade em torno do
melhor e roda a classificação completa de 560 combinações nos
finalistas. O resgate só é aceito pronto, com RMSE ≤60% do sem
sombra e |a| ≥0,1; senão vale o veredito sem sombra, sem
marcador inventado. Integrado à cascata ``unified_session``
como estágio ``shadow`` logo após o radial (custo medido em
fotos sem sombra: ~34–42 s de triagem recusando sem
pronto-errado). Sombra+gamma de captura (0,65/1,3) recusava no
resgate simples nas 3 verdades do arnês (RMSE 17–23, sem
WRONG); o resgate conjunto ``classify_by_transform_shadow_gamma``
tria (gamma, θ, offset, suavidade) juntos, como dobra+gamma.

Evidência da ferramenta: D (local, sintética). Hipóteses seguem
E; ``native_ready=false``. Alvo: PPSA38500, 01.002.002,
FW 13.60, entrada 1019, controle 674 intacto, arte sintética.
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

MIN_DEPTH = 0.1
READY_MAX_RMSE = 5.0
IMPROVEMENT_RATIO = 0.60
SCREEN_ANGLES = tuple(15.0 * i for i in range(12))
SCREEN_OFFSETS = tuple(-0.3 + 0.1 * i for i in range(7))
SCREEN_SOFTNESS = (0.01, 0.03, 0.08)
REFINE_SOFTNESS = (0.005, 0.01, 0.02, 0.03, 0.05, 0.08, 0.12)


class UnifiedShadowEdgeError(ValueError):
    """Observação/degradação inválida para a borda de sombra."""


def _check(condition, message):
    if not condition:
        raise UnifiedShadowEdgeError(message)


def _ready(verdict) -> bool:
    dimensions = verdict["dimensions"]
    return bool(
        verdict["best"]["rmse"] <= READY_MAX_RMSE
        and dimensions["transform"]["resolved"]
        and dimensions["alpha"]["resolved"]
        and (dimensions["channel"]["resolved"]
             or verdict.get("channel_family_ambiguity")))


def degrade_shadow(observed_by_transform, depth=0.0, angle_deg=0.0,
                   offset=0.0, softness=0.02, gx=0.0, gy=0.0,
                   k=0.0, gains=(1.0, 1.0, 1.0),
                   offsets=(0.0, 0.0, 0.0), noise=0.0, seed=1):
    """Degradação sintética: degrau de sombra + espacial/radial."""
    _check(isinstance(observed_by_transform, dict)
           and set(observed_by_transform)
           == set(uv_orientation.TRANSFORMS),
           "Observação deve trazer as 8 transformações candidatas.")
    _check(-uss.SHADOW_MAX <= depth <= -uss.SHADOW_MIN,
           f"profundidade de sombra fora do limite: {depth}")
    _check(0 <= angle_deg < 360 and -0.75 <= offset <= 0.75
           and 0.005 <= softness <= 0.5,
           "ângulo/offset/suavidade fora do modelo.")
    rng = random.Random(seed)
    result = {}
    for transform, observed in observed_by_transform.items():
        positions = uss._positions(transform)
        basis = uss._shadow_basis(positions, angle_deg, offset,
                                  softness)
        factors = uss._factors(positions, gx, gy, k, shadow=basis,
                               shadow_a=-depth)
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


def _screen_one(observed_by_transform, plain, angle_deg, offset,
                softness, alpha=None):
    """RMSE de uma combinação reajustada com a borda (triagem)."""
    best = plain["best"]
    channel = best["channel"]
    alpha = alpha or best["alpha"]
    transform = best["transform"]
    flat = um._validate_observed(observed_by_transform[transform])
    positions = uss._positions(transform)
    basis = uss._shadow_basis(positions, angle_deg, offset,
                              softness)
    basis = basis + [(angle_deg, offset, softness)]
    sources = [rgba for _group, _name, _box, rgba in um.REGIONS]
    samples = [(um.apply_channel(channel, rgba[:3]), rgba[3])
               for rgba in sources]
    if alpha == "alpha_blend_linear":
        _srgb_rmse, srgb_fit = uss._fit_spatial_affine(
            samples, flat, "alpha_blend_srgb", positions, True,
            shadow=basis)
        rmse, fit = uss._fit_spatial_blend_linear(
            samples, flat, positions, srgb_fit, True, shadow=basis)
        return rmse, fit
    return uss._fit_spatial_affine(
        samples, flat, alpha, positions, True, shadow=basis)


def screen_shadow(observed_by_transform, plain) -> list:
    """Grade (θ, offset, suavidade) na melhor combinação + refino.

    Devolve finalistas ``[(rmse_triagem, θ, offset, suavidade)]``
    separados (Δθ ≥30° ou Δoffset ≥0,2), melhor primeiro.
    """
    scored = []

    def scan(alpha=None):
        for angle in SCREEN_ANGLES:
            for offset in SCREEN_OFFSETS:
                for softness in SCREEN_SOFTNESS:
                    rmse, _fit = _screen_one(
                        observed_by_transform, plain, angle,
                        round(offset, 3), softness, alpha=alpha)
                    scored.append((rmse, angle, round(offset, 3),
                                   softness,
                                   alpha or plain["best"]["alpha"]))

    scan()
    scored.sort()
    if scored[0][0] > 4.0:
        # A melhor combinação sem sombra pode vir com o alfa
        # errado (como na dobra); expande para todas as hipóteses
        # de alfa no mesmo canal/transformação.
        for alpha in alpha_observation.HYPOTHESES:
            if alpha != plain["best"]["alpha"]:
                scan(alpha=alpha)
        scored.sort()
    # O refino usa o alfa que achou a bacia (pode ser o da
    # expansão, não o do plain: borda suave 90° lia
    # premultiplied e o refino nesse alfa escolhia suavidade
    # nítida demais, margem de alfa 5,93 contra portão 6).
    _rmse, best_angle, best_offset, best_soft, best_alpha = scored[0]
    refined = []
    for step_a in range(-3, 4):
        angle = (best_angle + 5.0 * step_a) % 360
        for step_o in range(-4, 5):
            offset = round(best_offset + 0.025 * step_o, 4)
            if not -0.75 <= offset <= 0.75:
                continue
            rmse, _fit = _screen_one(observed_by_transform, plain,
                                     angle, offset, best_soft,
                                     alpha=best_alpha)
            refined.append((rmse, angle, offset, best_soft,
                            best_alpha))
    refined.sort()
    _rmse, best_angle, best_offset, _soft, _a = refined[0]
    for softness in REFINE_SOFTNESS:
        for delta in (-0.1, -0.05, 0.0, 0.05, 0.1):
            offset = round(best_offset + delta, 4)
            if not -0.75 <= offset <= 0.75:
                continue
            rmse, _fit = _screen_one(observed_by_transform, plain,
                                     best_angle, offset, softness,
                                     alpha=best_alpha)
            refined.append((rmse, best_angle, offset, softness,
                            best_alpha))
    # Segunda passagem (θ, offset) na suavidade do melhor até
    # aqui: o offset ótimo muda com a suavidade (borda suave
    # verdadeira em offset −0,15 era refinada em −0,1 na
    # suavidade nítida da grade).
    refined.sort()
    _rmse, best_angle, best_offset, best_soft, _a = refined[0]
    for step_a in range(-3, 4):
        angle = (best_angle + 5.0 * step_a) % 360
        for step_o in range(-4, 5):
            offset = round(best_offset + 0.025 * step_o, 4)
            if not -0.75 <= offset <= 0.75:
                continue
            rmse, _fit = _screen_one(observed_by_transform, plain,
                                     angle, offset, best_soft,
                                     alpha=best_alpha)
            refined.append((rmse, angle, offset, best_soft,
                            best_alpha))
    pool = sorted(scored + refined)
    finalists = []
    for rmse, angle, offset, softness, _alpha in pool:
        if all(min(abs(angle - a), 360 - abs(angle - a)) >= 30
               or abs(offset - o) >= 0.2
               for _r, a, o, _s in finalists):
            finalists.append((rmse, angle, offset, softness))
        if len(finalists) >= 3:
            break
    # Diversidade de suavidade: borda suave é quase degenerada
    # com o gradiente e a triagem prefere a aproximação nítida,
    # mas a margem de alfa muda com a suavidade (medido: nítida
    # 5,93 contra portão 6, suave verdadeira pronta). Se nenhum
    # finalista é suave e a triagem sustenta um, ele entra.
    if finalists:
        _br, best_a, best_o, _bs = finalists[0]
        near_soft = any(
            soft >= 0.03
            and min(abs(angle - best_a),
                    360 - abs(angle - best_a)) < 30
            and abs(offset - best_o) < 0.2
            for _r, angle, offset, soft in finalists)
        if not near_soft:
            for rmse, angle, offset, softness, _alpha in pool:
                if (softness >= 0.03
                        and min(abs(angle - best_a),
                                360 - abs(angle - best_a)) < 30
                        and abs(offset - best_o) < 0.2
                        and rmse <= max(5.0, 1.5 * finalists[0][0])):
                    finalists.append((rmse, angle, offset,
                                      softness))
                    break
    return finalists


def classify_by_transform_shadow(observed_by_transform,
                                 plain=None) -> dict:
    """Espacial+radial; se não pronto, resgate por borda de sombra.

    ``plain`` permite reaproveitar o veredito radial já calculado.
    """
    if plain is None:
        plain = uss.classify_by_transform(observed_by_transform,
                                          radial=True)
    if _ready(plain):
        plain["shadow_rescue"] = {"attempted": False,
                                  "reason": "plain_ready"}
        return plain
    finalists = screen_shadow(observed_by_transform, plain)
    attempts = []
    best = None
    for screen_rmse, angle, offset, softness in finalists:
        verdict = uss.classify_by_transform(
            observed_by_transform, radial=True,
            shadow=(angle, offset, softness))
        attempts.append({
            "angle_deg": angle, "offset": offset,
            "softness": softness,
            "screen_rmse": round(screen_rmse, 3),
            "rmse": verdict["best"]["rmse"],
            "ready": _ready(verdict),
            "shadow_a": verdict["fit"]["shadow_a"],
        })
        if best is None or verdict["best"]["rmse"] < \
                best["best"]["rmse"]:
            best = verdict
    accepted = bool(
        best is not None and _ready(best)
        and best["best"]["rmse"]
        <= IMPROVEMENT_RATIO * plain["best"]["rmse"]
        and abs(best["fit"]["shadow_a"]) >= MIN_DEPTH)
    rescue = {
        "attempted": True,
        "plain_rmse": plain["best"]["rmse"],
        "finalists": attempts,
        "accepted": accepted,
        "screened": (len(SCREEN_ANGLES) * len(SCREEN_OFFSETS)
                     * len(SCREEN_SOFTNESS)),
    }
    if accepted:
        best["shadow_rescue"] = rescue
        best["method"] = "spatial_radial_shadow_edge_rescue"
        return best
    plain["shadow_rescue"] = rescue
    return plain


# Mesma grade grosseira de ln(gamma) da triagem dobra+gamma.
GAMMA_SCREEN_LOG_GRID = (-0.6, -0.4, -0.2, 0.2, 0.4, 0.6)


def _gamma_screen_score(observed_by_transform, plain, log_gamma,
                        angle_deg, offset, softness, alpha):
    corrected = ug.apply_gamma(observed_by_transform,
                               math.exp(-log_gamma))
    rmse, _fit = _screen_one(corrected, plain, angle_deg, offset,
                             softness, alpha=alpha)
    return rmse + ug.GAMMA_PENALTY * abs(log_gamma), rmse


def screen_shadow_gamma(observed_by_transform, plain) -> list:
    """Triagem conjunta (gamma, θ, offset, suavidade).

    Alfas triados: o da melhor combinação radial mais o par
    blend sRGB/linear, que é o que o gamma confunde (como em
    dobra+gamma). Devolve finalistas refinados ``[(score,
    rmse_triagem, ln_gamma, θ, offset, suavidade, alfa), ...]``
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
            for angle in SCREEN_ANGLES:
                for offset in SCREEN_OFFSETS:
                    for softness in SCREEN_SOFTNESS:
                        rmse, _fit = _screen_one(
                            corrected, plain, angle,
                            round(offset, 3), softness, alpha=alpha)
                        scored.append((
                            rmse + ug.GAMMA_PENALTY
                            * abs(log_gamma),
                            rmse, log_gamma, angle,
                            round(offset, 3), softness, alpha))
    scored.sort()
    # Refino do vencedor: gamma ±0,1 (passo 0,05), depois
    # (θ, offset, suavidade) local no gamma refinado, depois
    # gamma ±0,025 — mesmo desenho da triagem dobra+gamma.
    _s, _r, log_gamma, angle, offset, softness, alpha = scored[0]
    for delta in (-0.1, -0.05, 0.05, 0.1):
        score, rmse = _gamma_screen_score(
            observed_by_transform, plain, log_gamma + delta,
            angle, offset, softness, alpha)
        scored.append((score, rmse, round(log_gamma + delta, 4),
                       angle, offset, softness, alpha))
    scored.sort()
    _s, _r, log_gamma, angle, offset, softness, alpha = scored[0]
    corrected = ug.apply_gamma(observed_by_transform,
                               math.exp(-log_gamma))
    for step_a in range(-3, 4):
        cand_angle = (angle + 5.0 * step_a) % 360
        for step_o in range(-4, 5):
            cand_offset = round(offset + 0.025 * step_o, 4)
            if not -0.75 <= cand_offset <= 0.75:
                continue
            for cand_soft in REFINE_SOFTNESS:
                rmse, _fit = _screen_one(
                    corrected, plain, cand_angle, cand_offset,
                    cand_soft, alpha=alpha)
                scored.append((
                    rmse + ug.GAMMA_PENALTY * abs(log_gamma),
                    rmse, log_gamma, cand_angle, cand_offset,
                    cand_soft, alpha))
    scored.sort()
    _s, _r, log_gamma, angle, offset, softness, alpha = scored[0]
    for delta in (-0.025, 0.025):
        score, rmse = _gamma_screen_score(
            observed_by_transform, plain, log_gamma + delta,
            angle, offset, softness, alpha)
        scored.append((score, rmse, round(log_gamma + delta, 4),
                       angle, offset, softness, alpha))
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


def classify_by_transform_shadow_gamma(observed_by_transform,
                                       plain=None,
                                       shadow_verdict=None) -> dict:
    """Borda de sombra; se recusar, resgate conjunto sombra+gamma.

    Foto real vem com gamma de captura junto: medido, sombra
    0,5/45° + gamma 0,65/1,3 recusava no resgate simples nas 3
    verdades (RMSE 17–23, sem WRONG). Aqui a triagem conjunta
    (gamma, θ, offset, suavidade) roda só depois que o resgate
    sem gamma recusa, e a classificação completa roda na
    observação corrigida pelo gamma finalista. Aceitação:
    pronto, RMSE ≤60% do radial, |a| ≥0,1, score penalizado
    (RMSE + penalidade·|ln gamma|) ≤5 e saturação da observação
    **original** ≤10% — senão vale o veredito sem resgate, sem
    gamma nem marcador inventados. Limite herdado: se a melhor
    combinação radial já tiver a transformação errada, a triagem
    não resgata. ``shadow_verdict`` reaproveita o veredito do
    estágio de sombra já calculado, sem repetir a triagem.
    Integrado à cascata como estágio ``shadow_gamma`` após
    dobra+gamma (custo medido da triagem recusando ~110 s).
    """
    if shadow_verdict is not None:
        verdict = shadow_verdict
    else:
        verdict = classify_by_transform_shadow(
            observed_by_transform, plain=plain)
    if verdict.get("shadow_rescue", {}).get("accepted"):
        verdict["shadow_gamma_rescue"] = {
            "attempted": False, "reason": "shadow_accepted"}
        return verdict
    plain = verdict
    if _ready(plain):
        plain["shadow_gamma_rescue"] = {
            "attempted": False, "reason": "plain_ready"}
        return plain
    finalists = screen_shadow_gamma(observed_by_transform, plain)
    attempts = []
    best = None
    best_score = None
    best_log_gamma = None
    for score, screen_rmse, log_gamma, angle, offset, softness, \
            alpha in finalists:
        corrected = ug.apply_gamma(observed_by_transform,
                                   math.exp(-log_gamma))
        candidate = uss.classify_by_transform(
            corrected, radial=True,
            shadow=(angle, offset, softness))
        candidate_score = (candidate["best"]["rmse"]
                           + ug.GAMMA_PENALTY * abs(log_gamma))
        attempts.append({
            "gamma": round(math.exp(log_gamma), 4),
            "angle_deg": angle, "offset": offset,
            "softness": softness,
            "screen_alpha": alpha,
            "screen_rmse": round(screen_rmse, 3),
            "rmse": candidate["best"]["rmse"],
            "score": round(candidate_score, 3),
            "ready": _ready(candidate),
            "shadow_a": candidate["fit"]["shadow_a"],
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
        and abs(best["fit"]["shadow_a"]) >= MIN_DEPTH
        and best_score <= READY_MAX_RMSE
        and saturated_original <= uss.MAX_SATURATED_FRACTION)
    rescue = {
        "attempted": True,
        "plain_rmse": plain["best"]["rmse"],
        "finalists": attempts,
        "accepted": accepted,
        "screened": (len(GAMMA_SCREEN_LOG_GRID)
                     * len(SCREEN_ANGLES) * len(SCREEN_OFFSETS)
                     * len(SCREEN_SOFTNESS)),
    }
    if accepted:
        best["shadow_rescue"] = plain["shadow_rescue"]
        best["shadow_gamma_rescue"] = rescue
        best["gamma_estimate"] = round(math.exp(best_log_gamma), 4)
        best["saturated_fraction_original"] = round(
            saturated_original, 3)
        best["method"] = "spatial_radial_shadow_gamma_rescue"
        return best
    plain["shadow_gamma_rescue"] = rescue
    return plain


def classify_photo(image, quad) -> dict:
    """Amostragem em perspectiva + espacial/radial/borda."""
    observed = {t: um.sample_unified(image, quad, t)
                for t in uv_orientation.TRANSFORMS}
    verdict = classify_by_transform_shadow(observed)
    verdict["method"] = "perspective_" + verdict.get(
        "method", "spatial_radial")
    return verdict


def evaluate_photo(image, quad, provenance) -> dict:
    """Sessão de uma foto só, robusta a borda, c/ proveniência."""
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
    ("sombra_0.3_0graus", {"depth": 0.3, "angle_deg": 0.0,
                           "noise": 2.0}),
    ("sombra_0.5_45graus", {"depth": 0.5, "angle_deg": 45.0,
                            "offset": 0.1, "softness": 0.01,
                            "noise": 2.0}),
    ("sombra_0.5_90graus_suave", {"depth": 0.5, "angle_deg": 90.0,
                                  "offset": -0.15,
                                  "softness": 0.05, "noise": 2.0}),
    ("sombra_0.4_30+gradiente", {"depth": 0.4, "angle_deg": 30.0,
                                 "gx": 0.4, "gy": -0.3, "k": 0.5,
                                 "noise": 2.0}),
)


def shadow_report() -> dict:
    """Arnês: verdades × bordas de sombra, sem/com resgate."""
    rows = []
    for truth in HARNESS_TRUTHS:
        simulated = um.simulate_by_transform(*truth)
        for name, kwargs in HARNESS_CASES:
            observed = degrade_shadow(simulated, **kwargs)
            plain = uss.classify_by_transform(observed, radial=True)
            verdict = classify_by_transform_shadow(observed)
            judged = uss._judge(truth, verdict)
            rows.append({
                "truth": list(truth),
                "case": name,
                "plain_rmse": plain["best"]["rmse"],
                "plain_ready": _ready(plain),
                "rmse": verdict["best"]["rmse"],
                "ready": _ready(verdict),
                "judged": judged,
                "shadow_edge": verdict["fit"].get("shadow_edge"),
                "shadow_a": verdict["fit"].get("shadow_a"),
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


def shadow_gamma_report() -> dict:
    """Arnês sombra+gamma: verdades × gammas, resgate conjunto."""
    rows = []
    for truth in HARNESS_TRUTHS:
        simulated = um.simulate_by_transform(*truth)
        for gamma in GAMMA_HARNESS_GAMMAS:
            observed = ug.apply_gamma(
                degrade_shadow(simulated, depth=0.5, angle_deg=45.0,
                               offset=0.1, softness=0.01, noise=2.0),
                gamma)
            verdict = classify_by_transform_shadow_gamma(observed)
            judged = uss._judge(truth, verdict)
            rows.append({
                "truth": list(truth),
                "gamma": gamma,
                "gamma_estimate": verdict.get("gamma_estimate"),
                "rmse": verdict["best"]["rmse"],
                "ready": _ready(verdict),
                "accepted": verdict["shadow_gamma_rescue"]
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
    report = report or shadow_report()
    gamma_report = gamma_report or shadow_gamma_report()
    lines = [
        "# Borda de sombra do marcador unificado",
        "",
        ("Metade da peça na sombra (sol pela janela, sombra do "
         "braço/parede) é um degrau de iluminação ao longo de uma "
         "reta — degradação que gradiente, radial, blob local e "
         "dobra periódica não representam (medido: profundidade "
         "0,3 já deixa o espacial+radial em RMSE ~10 ambíguo, 0,5 "
         "em ~15–20; distorção de lente barril só derruba em "
         "k = −0,3). Modelo: fator "
         "`1 + a·σ((d − offset)/softness)` compondo "
         "multiplicativamente com gradiente+radial, penalidade "
         "por `a²`. A busca tria (θ passo 15°, offset −0,3–0,3 "
         "passo 0,1, suavidade 0,01/0,03/0,08) só na melhor "
         "combinação sem sombra, refina (θ, offset, suavidade) e "
         "roda a classificação completa nos finalistas; o resgate "
         "exige pronto, RMSE ≤60% do sem sombra e |a| ≥0,1, "
         "senão vale o veredito sem sombra."),
        "",
        (f"Arnês sintético (3 verdades × 5 casos, nível de "
         f"observação): prontos sem resgate "
         f"{report['ready_plain']}/{len(report['rows'])}, com "
         f"resgate {report['ready_after']}/{len(report['rows'])}, "
         f"WRONG {report['wrong']}."),
        "",
        ("| Verdade | Caso | Sem sombra (RMSE) | Com resgate "
         "(RMSE) | θ/offset/suavidade | a |"),
        "|---|---|---|---|---|---|",
    ]
    for row in report["rows"]:
        edge = row["shadow_edge"]
        fitted = (f"{edge[0]}°/{edge[1]}/{edge[2]}" if edge
                  else "—")
        lines.append(
            f"| {'/'.join(row['truth'])} | {row['case']} "
            f"| {row['plain_rmse']} | {row['rmse']} "
            f"| {fitted} | {row['shadow_a']} |")
    lines += [
        "",
        "## Borda de sombra + gamma de captura (resgate conjunto)",
        "",
        ("Foto real vem com gamma junto, e sombra+gamma recusava "
         "no resgate acima (medido: sombra 0,5/45° + gamma "
         "0,65/1,3, RMSE 17–23 nas 3 verdades, sem WRONG). "
         "(gamma, θ, offset, suavidade) são triados juntos: grade "
         "grosseira de ln(gamma) ±0,2–0,6 passo 0,2 × grade "
         "(θ, offset, suavidade) nos alfas plausíveis (o da "
         "melhor combinação radial + par blend sRGB/linear), "
         "refino de gamma e da borda, classificação completa na "
         "observação corrigida. Aceitação exige pronto, RMSE "
         "≤60% do radial, |a| ≥0,1, score penalizado por "
         "|ln gamma| ≤5 e saturação da observação original "
         "≤10%. Integração à cascata fica para ciclo futuro, "
         "após medir o custo sem sombra+gamma."),
        "",
        (f"Arnês sintético (3 verdades × gamma "
         f"{'/'.join(str(g) for g in GAMMA_HARNESS_GAMMAS)}, "
         f"sombra 0,5/45°): prontos com resgate conjunto "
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
        ("Limite: se a melhor combinação sem sombra já tiver a "
         "transformação errada, a triagem não resgata. Evidência "
         "D (local, sintética); hipóteses seguem E e "
         "`native_ready=false`. Alvo PPSA38500, 01.002.002, "
         "FW 13.60, entrada 1019, controle 674 intacto."),
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", action="store_true")
    parser.add_argument("--markdown", action="store_true")
    args = parser.parse_args()
    if args.markdown:
        print(to_markdown())
    else:
        print(json.dumps(shadow_report(), indent=2,
                         ensure_ascii=False))


if __name__ == "__main__":
    main()
