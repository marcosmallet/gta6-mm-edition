"""Resgate triplo sombra+dobra+brilho local do marcador unificado.

A foto real pode juntar as três degradações: metade da peça na
sombra (degrau), dobras do tecido (periódico) **e** um brilho
local do flash (blob gaussiano). Medido (arnês sintético,
sombra 0,5/45° + dobra 0,2 f=5 θ=30° + brilho amp 40 centro
(0,2;−0,1) σ 0,25, ruído 2): o radial fica em RMSE 24,955 sem
leitura, o resgate sombra+dobra barra no portão de evidência
de dois termos (razões 0,949/0,89 — o blob infla as grades
isoladas) e o classificador de luz local isolado também
recusa. Com os três termos nos parâmetros verdadeiros o RMSE
bruto é ~3,2, mas o score penalizado fica ~6,1 (as
penalidades dos três termos somam ~2,9) e a margem do alfa
~5,6, abaixo do portão de pronto genérico (RMSE penalizado
≤5 e margem ≥6): o portão genérico foi calibrado para um
termo só e rejeita a leitura correta aqui.

Busca alternada como no resgate sombra+dobra, com um estágio
a mais: sementes de sombra separadas da grade, grade de dobra
na semente, grade de centro/σ do blob, e refinos alternados
dobra→sombra→local (o refino fino de centro/σ e da suavidade
da sombra importa: sem ele o RMSE bruto fica 3,01 e a margem
do alfa 5,65; com ele, 2,76 e 5,76). Para na primeira semente
que acha a bacia (score de triagem ≤6,5); se nenhuma acha,
expande para as outras hipóteses de alfa (com brilho amp 80
o radial escolhe alfa errado e a semente do topo é espúria).

Portão próprio, validado contra controles negativos medidos
— não é afrouxamento do genérico, é outro critério para três
termos: RMSE **bruto** ≤4, score penalizado ≤60% do radial,
transformação resolvida (margem ≥6), margem do alfa ≥4,5,
canal resolvido ou rival da mesma família, os três termos
significativos ao mesmo tempo (|shadow_a| ≥0,1, amplitude da
dobra ≥0,05, brilho local amp ≥15 ou |s| ≥0,15) e saturação
≤10%. Controles: sombra+dobra sem brilho acha a bacia mas o
termo local fica espúrio (amp 2,41, s 0,03) e recusa;
gamma 0,65+gradiente fica com RMSE bruto 5,786, amplitude de
dobra 0,043 e alfa errado — recusa sem marcador inventado.
A dimensão alfa **não** é marcada resolvida (a margem segue
abaixo de 6); quem aceita é este portão, registrado no
veredito.

Evidência da ferramenta: D (local, sintética). Hipóteses
seguem E; ``native_ready=false``. Alvo: PPSA38500,
01.002.002, FW 13.60, entrada 1019, controle 674 intacto,
arte sintética.
"""

from __future__ import annotations

import argparse
import json
import math

from . import alpha_observation, observation_session, uv_orientation
from . import unified_gamma as ug
from . import unified_local_light as ull
from . import unified_marker as um
from . import unified_shadow_edge as use
from . import unified_shadow_wrinkle as usw
from . import unified_spatial_shading as uss
from . import unified_wrinkle_shading as uws

MIN_DEPTH = use.MIN_DEPTH
MIN_AMPLITUDE = uws.MIN_AMPLITUDE
MIN_LOCAL_AMP = 15.0
MIN_LOCAL_SHADOW = 0.15
MAX_RAW_RMSE = 4.0
MIN_ALPHA_MARGIN = 4.5
IMPROVEMENT_RATIO = 0.60
BASIN_MAX_SCORE = 6.5
# Bacia da varredura de gamma sobre finalistas do triplo: o
# triplo aceito já pontua 5,492 e a penalidade de gamma soma
# ~0,86 (gamma 0,65), piso ~6,4 — o portão 6,5 do
# sombra+dobra+gamma não deixa margem para finalista ajustado
# sob gamma (medido: score 7,021, gamma estimado 0,7408, e a
# corrigida aceita no portão triplo). É só guarda de custo;
# quem aceita segue sendo o portão triplo na corrigida.
GAMMA_SCREEN_MAX_SCORE = 7.5
LOCAL_CENTERS = tuple(
    (x, y) for x in (-0.4, -0.2, 0.0, 0.2, 0.4)
    for y in (-0.4, -0.2, 0.0, 0.2, 0.4))
LOCAL_SIGMAS = (0.15, 0.25, 0.35)
REFINE_SIGMAS = (0.12, 0.14, 0.16, 0.18, 0.20, 0.22, 0.25, 0.32,
                 0.40)


class UnifiedShadowWrinkleLocalError(ValueError):
    """Observação inválida para o resgate triplo."""


def _check(condition, message):
    if not condition:
        raise UnifiedShadowWrinkleLocalError(message)


def degrade_shadow_wrinkle_local(observed_by_transform, amp=40.0,
                                 center=(0.2, -0.1), sigma=0.25,
                                 local_shadow=0.0, noise=2.0,
                                 **shadow_wrinkle_kwargs):
    """Degradação sintética: sombra × dobra, depois blob local."""
    shadow_wrinkle_kwargs.setdefault("noise", noise)
    degraded = usw.degrade_shadow_wrinkle(
        observed_by_transform, **shadow_wrinkle_kwargs)
    return ull.degrade_local(degraded, amp=amp, shadow=local_shadow,
                             center=center, sigma=sigma)


def _screen_one(observed_by_transform, plain, wrinkle=None,
                shadow=None, local=None, alpha=None):
    """Score penalizado de uma combinação com os três termos."""
    best = plain["best"]
    channel = best["channel"]
    alpha = alpha or best["alpha"]
    transform = best["transform"]
    flat = um._validate_observed(observed_by_transform[transform])
    positions = uss._positions(transform)
    wrinkle_basis = None
    if wrinkle is not None:
        sins, coss = uss._wrinkle_basis(positions, wrinkle[0],
                                        wrinkle[1])
        wrinkle_basis = (sins, coss, tuple(wrinkle))
    shadow_basis = None
    if shadow is not None:
        shadow_basis = uss._shadow_basis(positions, shadow[0],
                                         shadow[1], shadow[2])
        shadow_basis = shadow_basis + [tuple(shadow)]
    local_w = (uss._local_weights(positions, local[0], local[1])
               if local is not None else None)
    sources = [rgba for _group, _name, _box, rgba in um.REGIONS]
    samples = [(um.apply_channel(channel, rgba[:3]), rgba[3])
               for rgba in sources]
    kwargs = {
        "wrinkle": wrinkle_basis,
        "shadow": shadow_basis,
        "local_w": local_w,
        "local_center": local[0] if local is not None else None,
        "local_sigma": local[1] if local is not None else None,
    }
    if alpha == "alpha_blend_linear":
        _srgb_rmse, srgb_fit = uss._fit_spatial_affine(
            samples, flat, "alpha_blend_srgb", positions, True,
            **kwargs)
        return uss._fit_spatial_blend_linear(
            samples, flat, positions, srgb_fit, True, **kwargs)
    return uss._fit_spatial_affine(
        samples, flat, alpha, positions, True, **kwargs)


def _refine_wrinkle(observed, plain, shadow, local, wrinkle,
                    alpha=None):
    refined = []
    for delta_f in (-0.1, -0.05, -0.025, 0.0, 0.025, 0.05, 0.1):
        freq = round(wrinkle[0] + delta_f, 3)
        if freq < 0.5:
            continue
        for delta_a in (-3.0, -1.5, 0.0, 1.5, 3.0):
            angle = (wrinkle[1] + delta_a) % 180
            score, _fit = _screen_one(
                observed, plain, wrinkle=(freq, angle),
                shadow=shadow, local=local, alpha=alpha)
            refined.append((score, freq, angle))
    refined.sort()
    return refined[0]


def _refine_shadow(observed, plain, wrinkle, local, shadow,
                   alpha=None):
    refined = []
    for delta_a in (-5.0, -2.5, 0.0, 2.5, 5.0):
        angle = (shadow[0] + delta_a) % 360
        for delta_o in (-0.025, -0.0125, 0.0, 0.0125, 0.025):
            offset = round(shadow[1] + delta_o, 4)
            if not -0.75 <= offset <= 0.75:
                continue
            for softness in use.REFINE_SOFTNESS:
                score, _fit = _screen_one(
                    observed, plain, wrinkle=wrinkle,
                    shadow=(angle, offset, softness), local=local,
                    alpha=alpha)
                refined.append((score, angle, offset, softness))
    refined.sort()
    return refined[0]


def _refine_local(observed, plain, wrinkle, shadow, local,
                  alpha=None):
    refined = []
    for delta_x in (-0.05, -0.025, 0.0, 0.025, 0.05):
        for delta_y in (-0.05, -0.025, 0.0, 0.025, 0.05):
            center = (round(local[0][0] + delta_x, 4),
                      round(local[0][1] + delta_y, 4))
            if not all(-0.75 <= value <= 0.75 for value in center):
                continue
            for sigma in REFINE_SIGMAS:
                score, _fit = _screen_one(
                    observed, plain, wrinkle=wrinkle,
                    shadow=shadow, local=(center, sigma),
                    alpha=alpha)
                refined.append((score, center, sigma))
    refined.sort()
    return refined[0]


def _alternate(observed, plain, shadow_seed, alpha=None):
    """Grade de dobra + grade local + refinos alternados.

    Devolve ``(score_triagem, dobra, sombra, local)``.
    """
    _seed_score, angle, offset, softness = shadow_seed
    shadow = (angle, offset, softness)
    scored = []
    for freq in uws.SCREEN_FREQS:
        for wrinkle_angle in uws.SCREEN_ANGLES:
            score, _fit = _screen_one(
                observed, plain, wrinkle=(freq, wrinkle_angle),
                shadow=shadow, alpha=alpha)
            scored.append((score, freq, wrinkle_angle))
    scored.sort()
    wrinkle = (scored[0][1], scored[0][2])
    scored = []
    for center in LOCAL_CENTERS:
        for sigma in LOCAL_SIGMAS:
            score, _fit = _screen_one(
                observed, plain, wrinkle=wrinkle, shadow=shadow,
                local=(center, sigma), alpha=alpha)
            scored.append((score, center, sigma))
    scored.sort()
    local = (scored[0][1], scored[0][2])
    score = scored[0][0]
    if score > 2 * BASIN_MAX_SCORE:
        # Semente/alfa sem promessa de bacia (medido amp 80 na
        # semente espúria: grade local em 20,9): não paga os
        # refinos alternados, como a sonda da expansão de alfa
        # do resgate sombra+dobra.
        return score, wrinkle, shadow, local
    for _round in range(3):
        _score, freq, wrinkle_angle = _refine_wrinkle(
            observed, plain, shadow, local, wrinkle, alpha=alpha)
        wrinkle = (freq, wrinkle_angle)
        _score, angle, offset, softness = _refine_shadow(
            observed, plain, wrinkle, local, shadow, alpha=alpha)
        shadow = (angle, offset, softness)
        improved, center, sigma = _refine_local(
            observed, plain, wrinkle, shadow, local, alpha=alpha)
        local = (center, sigma)
        if improved >= score - 0.01:
            score = min(score, improved)
            break
        score = improved
    return score, wrinkle, shadow, local


def screen_shadow_wrinkle_local(observed, plain) -> list:
    """Triagem alternada a partir das sementes de sombra.

    Devolve finalistas ``[(score, dobra, sombra, local), ...]``
    melhor primeiro, com parada antecipada na bacia e expansão
    de alfa se ela não aparece nas sementes do alfa do plain.
    """
    finalists = []
    for seed in usw._shadow_seeds(observed, plain):
        finalists.append(_alternate(observed, plain, seed))
        if finalists[-1][0] <= BASIN_MAX_SCORE:
            break
    finalists.sort(key=lambda row: row[0])
    if finalists[0][0] > BASIN_MAX_SCORE:
        for alpha in alpha_observation.HYPOTHESES:
            if alpha == plain["best"]["alpha"]:
                continue
            seed = usw._shadow_seeds(observed, plain, alpha=alpha,
                                     limit=1)[0]
            candidate = _alternate(observed, plain, seed,
                                   alpha=alpha)
            finalists.append(candidate)
            if candidate[0] <= BASIN_MAX_SCORE:
                break
        finalists.sort(key=lambda row: row[0])
    return finalists[:3]


def _channel_family_ok(verdict) -> bool:
    dimension = verdict["dimensions"]["channel"]
    if dimension["resolved"]:
        return True
    best = verdict["best"]["channel"]
    rival = dimension["nearest_rival"]
    return any(best in family and rival in family
               for family in uss.CHANNEL_FAMILIES.values())


def _gate(verdict, plain) -> dict:
    """Portão próprio do resgate triplo (ver docstring)."""
    fit = verdict["fit"]
    dimensions = verdict["dimensions"]
    local_significant = bool(
        fit["local_amp"] >= MIN_LOCAL_AMP
        or abs(fit["local_shadow"]) >= MIN_LOCAL_SHADOW)
    checks = {
        "raw_rmse": fit["raw_rmse"] <= MAX_RAW_RMSE,
        "improvement": verdict["best"]["rmse"]
        <= IMPROVEMENT_RATIO * plain["best"]["rmse"],
        "transform_resolved": dimensions["transform"]["resolved"],
        "alpha_margin": dimensions["alpha"]["margin"]
        >= MIN_ALPHA_MARGIN,
        "channel_family": _channel_family_ok(verdict),
        "shadow_significant": abs(fit["shadow_a"]) >= MIN_DEPTH,
        "wrinkle_significant": fit["wrinkle_amplitude"]
        >= MIN_AMPLITUDE,
        "local_significant": local_significant,
        "saturation": verdict["saturated_fraction"]
        <= uss.MAX_SATURATED_FRACTION,
    }
    return {"checks": checks, "accepted": all(checks.values())}


def classify_by_transform_shadow_wrinkle_local(
        observed_by_transform, plain=None) -> dict:
    """Espacial+radial; se não pronto, resgate triplo.

    ``plain`` permite reaproveitar o veredito radial já
    calculado. Aceitação só pelo portão próprio de três termos
    (``_gate``); a dimensão alfa não é marcada resolvida.
    """
    _check(isinstance(observed_by_transform, dict)
           and set(observed_by_transform)
           == set(uv_orientation.TRANSFORMS),
           "Observação deve trazer as 8 transformações candidatas.")
    if plain is None:
        plain = uss.classify_by_transform(observed_by_transform,
                                          radial=True)
    if usw._ready(plain):
        plain["shadow_wrinkle_local_rescue"] = {
            "attempted": False, "reason": "plain_ready"}
        return plain
    finalists = screen_shadow_wrinkle_local(observed_by_transform,
                                            plain)
    attempts = []
    best = None
    for screen_score, wrinkle, shadow, local in finalists:
        verdict = uss.classify_by_transform(
            observed_by_transform, radial=True, wrinkle=wrinkle,
            shadow=shadow, local_center=local[0],
            local_sigma=local[1])
        gate = _gate(verdict, plain)
        attempts.append({
            "freq": wrinkle[0], "wrinkle_angle_deg": wrinkle[1],
            "shadow_angle_deg": shadow[0], "offset": shadow[1],
            "softness": shadow[2],
            "local_center": list(local[0]),
            "local_sigma": local[1],
            "screen_score": round(screen_score, 3),
            "rmse": verdict["best"]["rmse"],
            "raw_rmse": verdict["fit"]["raw_rmse"],
            "alpha_margin": verdict["dimensions"]["alpha"]
            ["margin"],
            "amplitude": verdict["fit"]["wrinkle_amplitude"],
            "shadow_a": verdict["fit"]["shadow_a"],
            "local_amp": verdict["fit"]["local_amp"],
            "local_shadow": verdict["fit"]["local_shadow"],
            "gate": gate,
        })
        if best is None or verdict["best"]["rmse"] < \
                best["best"]["rmse"]:
            best = verdict
    rescue = {
        "attempted": True,
        "plain_rmse": plain["best"]["rmse"],
        "finalists": attempts,
        "accepted": bool(attempts and _gate(best, plain)
                         ["accepted"]),
    }
    if rescue["accepted"]:
        best["shadow_wrinkle_local_rescue"] = rescue
        best["method"] = "spatial_radial_shadow_wrinkle_local_rescue"
        if not best["dimensions"]["channel"]["resolved"]:
            # Ambiguidade só dentro da família do canal; o alfa
            # segue não resolvido pelo portão genérico.
            best["channel_family_ambiguity"] = True
        return best
    plain["shadow_wrinkle_local_rescue"] = rescue
    return plain


def screen_shadow_wrinkle_local_gamma(observed, plain,
                                       finalists) -> list:
    """Varredura de ln(gamma) sobre os finalistas do triplo.

    Como no sombra+dobra+gamma: varre também as hipóteses de
    alfa (com gamma o radial pode escolher alfa errado) e
    refina o vencedor em ±0,05 e ±0,025. Score inclui a
    penalidade de gamma de ``unified_gamma``. Devolve
    ``[(score, rmse_triagem, ln_gamma, dobra, sombra, local,
    alfa), ...]`` melhor primeiro. A aceitação não muda: quem
    decide é o portão triplo na observação corrigida.
    """
    scored = []
    for attempt in finalists:
        wrinkle = (attempt["freq"],
                   attempt["wrinkle_angle_deg"])
        shadow = (attempt["shadow_angle_deg"], attempt["offset"],
                  attempt["softness"])
        local = (tuple(attempt["local_center"]),
                 attempt["local_sigma"])
        for alpha in alpha_observation.HYPOTHESES:
            for log_gamma in usw.GAMMA_LOG_GRID:
                corrected = ug.apply_gamma(observed,
                                           math.exp(-log_gamma))
                rmse, _fit = _screen_one(
                    corrected, plain, wrinkle=wrinkle,
                    shadow=shadow, local=local, alpha=alpha)
                scored.append((rmse + ug.GAMMA_PENALTY
                               * abs(log_gamma), rmse, log_gamma,
                               wrinkle, shadow, local, alpha))
    scored.sort(key=lambda row: row[0])
    for step in (0.05, 0.025):
        _s, _r, log_gamma, wrinkle, shadow, local, alpha = \
            scored[0]
        for delta in (-step, step):
            candidate = round(log_gamma + delta, 4)
            corrected = ug.apply_gamma(observed,
                                       math.exp(-candidate))
            rmse, _fit = _screen_one(
                corrected, plain, wrinkle=wrinkle, shadow=shadow,
                local=local, alpha=alpha)
            scored.append((rmse + ug.GAMMA_PENALTY
                           * abs(candidate), rmse, candidate,
                           wrinkle, shadow, local, alpha))
        scored.sort(key=lambda row: row[0])
    return scored


def classify_by_transform_shadow_wrinkle_local_gamma(
        observed_by_transform, plain=None,
        triple_verdict=None) -> dict:
    """Triplo; se recusar, resgate conjunto com gamma.

    Só roda sobre finalistas de um triplo que tentou e recusou.
    Medido (sombra+dobra+brilho amp 40 + gamma 0,65): o triplo
    recusa com RMSE bruto 5,459 e margem de alfa 2,702, sem
    WRONG. A corrigida pelo gamma vencedor só é classificada
    se a varredura promete bacia (score ≤
    ``GAMMA_SCREEN_MAX_SCORE``); aceitação exige o portão
    triplo aceito na corrigida, RMSE ≤60% do radial original
    e saturação da observação **original** ≤10% — senão vale o
    veredito sem gamma. O alfa segue não marcado resolvido.
    ``triple_verdict`` reaproveita o estágio já calculado.
    """
    if triple_verdict is not None:
        verdict = triple_verdict
    else:
        verdict = classify_by_transform_shadow_wrinkle_local(
            observed_by_transform, plain=plain)
    rescue = verdict.get("shadow_wrinkle_local_rescue", {})
    if rescue.get("accepted"):
        verdict["shadow_wrinkle_local_gamma_rescue"] = {
            "attempted": False, "reason": "triple_accepted"}
        return verdict
    if not rescue.get("attempted") or not rescue.get("finalists"):
        verdict["shadow_wrinkle_local_gamma_rescue"] = {
            "attempted": False,
            "reason": rescue.get("reason", "triple_not_attempted")}
        return verdict
    plain = verdict
    scored = screen_shadow_wrinkle_local_gamma(
        observed_by_transform, plain, rescue["finalists"])
    score, screen_rmse, log_gamma, wrinkle, shadow, local, \
        alpha = scored[0]
    gamma_rescue = {
        "attempted": True,
        "plain_rmse": plain["best"]["rmse"],
        "screen_score": round(score, 3),
        "screen_rmse": round(screen_rmse, 3),
        "gamma_screen": round(math.exp(log_gamma), 4),
        "alpha_screen": alpha,
        "freq": wrinkle[0], "wrinkle_angle_deg": wrinkle[1],
        "shadow_angle_deg": shadow[0], "offset": shadow[1],
        "softness": shadow[2],
        "local_center": list(local[0]), "local_sigma": local[1],
        "accepted": False,
    }
    if score > GAMMA_SCREEN_MAX_SCORE:
        gamma_rescue["reason"] = "gamma_screen_above_basin_gate"
        plain["shadow_wrinkle_local_gamma_rescue"] = gamma_rescue
        return plain
    corrected = ug.apply_gamma(observed_by_transform,
                               math.exp(-log_gamma))
    candidate = classify_by_transform_shadow_wrinkle_local(
        corrected)
    candidate_score = (candidate["best"]["rmse"]
                       + ug.GAMMA_PENALTY * abs(log_gamma))
    saturated_original = use._original_saturated_fraction(
        observed_by_transform, candidate["best"]["transform"])
    gamma_rescue.update({
        "rmse": candidate["best"]["rmse"],
        "score": round(candidate_score, 3),
        "raw_rmse": candidate["fit"].get("raw_rmse"),
        "alpha_margin": candidate["dimensions"]["alpha"]
        ["margin"],
        "saturated_fraction_original": round(
            saturated_original, 3),
    })
    accepted = bool(
        candidate.get("shadow_wrinkle_local_rescue", {})
        .get("accepted")
        and candidate["best"]["rmse"]
        <= IMPROVEMENT_RATIO * plain["best"]["rmse"]
        and saturated_original <= uss.MAX_SATURATED_FRACTION)
    gamma_rescue["accepted"] = accepted
    if accepted:
        candidate["shadow_wrinkle_local_gamma_rescue"] = \
            gamma_rescue
        candidate["gamma_estimate"] = round(
            math.exp(log_gamma), 4)
        candidate["saturated_fraction_original"] = round(
            saturated_original, 3)
        candidate["method"] = (
            "spatial_radial_shadow_wrinkle_local_gamma_rescue")
        return candidate
    plain["shadow_wrinkle_local_gamma_rescue"] = gamma_rescue
    return plain


def classify_photo(image, quad) -> dict:
    """Amostragem em perspectiva + radial/resgate triplo."""
    observed = {t: um.sample_unified(image, quad, t)
                for t in uv_orientation.TRANSFORMS}
    verdict = classify_by_transform_shadow_wrinkle_local(observed)
    verdict["method"] = "perspective_" + verdict.get(
        "method", "spatial_radial")
    return verdict


def evaluate_photo(image, quad, provenance) -> dict:
    """Sessão de uma foto só, robusta ao resgate triplo."""
    problems = observation_session.validate_provenance(provenance)
    verdict = classify_photo(image, quad)
    accepted = verdict.get("shadow_wrinkle_local_rescue", {}) \
        .get("accepted", False)
    if problems:
        session_verdict = "blocked_provenance"
    elif verdict["verdict"] == "incompatible":
        session_verdict = "incompatible"
    elif usw._ready(verdict) or accepted:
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
        "note": ("Nenhum veredito eleva evidência sem fonte "
                 "registrada e revisão humana."),
    }


HARNESS_TRUTHS = usw.HARNESS_TRUTHS


def shadow_wrinkle_local_report(truths=HARNESS_TRUTHS[:1],
                                amps=(40.0,)) -> dict:
    """Arnês: verdades × sombra+dobra+brilho (minutos por caso)."""
    rows = []
    for truth in truths:
        simulated = um.simulate_by_transform(*truth)
        for amp in amps:
            observed = degrade_shadow_wrinkle_local(
                simulated, amp=amp)
            verdict = classify_by_transform_shadow_wrinkle_local(
                observed)
            rescue = verdict["shadow_wrinkle_local_rescue"]
            rows.append({
                "truth": list(truth), "amp": amp,
                "plain_rmse": rescue.get("plain_rmse"),
                "rmse": verdict["best"]["rmse"],
                "raw_rmse": verdict["fit"].get("raw_rmse"),
                "accepted": rescue["accepted"],
                "alpha_margin": verdict["dimensions"]["alpha"]
                ["margin"],
                "judged": uss._judge(truth, verdict),
            })
    return {
        "target": um.TARGET, "rows": rows,
        "accepted_after": sum(r["accepted"] for r in rows),
        "wrong": sum(1 for r in rows
                     if "WRONG" in r["judged"].values()),
        "evidence": "D", "native_ready": False,
    }


def to_markdown(report=None) -> str:
    report = report or shadow_wrinkle_local_report()
    lines = [
        ("# Resgate triplo sombra+dobra+brilho local do marcador "
         "unificado"),
        "",
        ("Evidência D (ferramenta local, arte sintética). Sombra, "
         "dobras e brilho local do flash coexistem na foto real; "
         "medido (amp 40), o radial fica em RMSE 24,955, o "
         "resgate sombra+dobra barra no portão de evidência "
         "(razões 0,949/0,89) e o oráculo triplo tem RMSE bruto "
         "~3,2 mas score penalizado ~6,1 e margem de alfa ~5,6, "
         "abaixo do portão genérico de um termo. A busca é "
         "alternada (sementes de sombra, grade de dobra, grade "
         "de centro/σ do blob, refinos finos) com expansão de "
         "alfa se a bacia não aparece, e a aceitação usa portão "
         "próprio de três termos: RMSE bruto ≤4, score ≤60% do "
         "radial, transformação resolvida, margem de alfa ≥4,5, "
         "canal resolvido ou da mesma família, os três termos "
         "significativos e saturação ≤10%. Controles negativos "
         "medidos recusam: sombra+dobra sem brilho (termo local "
         "espúrio amp 2,41) e gamma 0,65+gradiente (RMSE bruto "
         "5,786, amplitude 0,043, alfa errado). A dimensão alfa "
         "não é marcada resolvida."
         'Resgate quádruplo sombra+dobra+brilho+gamma: varredura de ln(gamma) sobre os finalistas recusados do triplo, também nas hipóteses de alfa, com bacia própria 7,5 (o triplo aceito pontua 5,492 e a penalidade de gamma soma ~0,86; medido score 7,021 com gamma estimado 0,7408 para gamma verdadeiro 0,65, amp 40) e aceitação só pelo portão triplo na observação corrigida (RMSE bruto 3,511, margem de alfa 4,622, alfa segue não resolvido, zero WRONG).'),
        "",
        (f"Arnês: {report['accepted_after']}/"
         f"{len(report['rows'])} aceitos pelo portão triplo, "
         f"{report['wrong']} WRONG."),
        "",
        ("| Verdade | Amp | RMSE radial | RMSE resgate | RMSE "
         "bruto | Margem alfa | Aceito | Julgamento |"),
        "|---|---:|---:|---:|---:|---:|---|---|",
    ]
    for row in report["rows"]:
        lines.append(
            f"| {'/'.join(row['truth'])} | {row['amp']} | "
            f"{row['plain_rmse']} | {row['rmse']} | "
            f"{row['raw_rmse']} | {row['alpha_margin']} | "
            f"{'sim' if row['accepted'] else 'não'} | "
            f"{row['judged']} |")
    lines += [
        "",
        ("Hipóteses seguem E; `native_ready=false`; controle 674 "
         "intacto."),
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", action="store_true",
                        help="imprime o relatório do arnês em "
                             "Markdown")
    args = parser.parse_args()
    if args.report:
        print(to_markdown())
    else:
        observed = um.simulate_by_transform(
            "identity", "slot4_direct_rgb", "alpha_blend_srgb")
        print(json.dumps(
            classify_by_transform_shadow_wrinkle_local(observed),
            indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
