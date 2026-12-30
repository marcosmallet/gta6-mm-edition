"""Resgate conjunto sombra+dobra do marcador unificado.

A foto real pode ter as duas degradações ao mesmo tempo: metade da
peça na sombra (degrau de iluminação) **e** dobras do tecido
(sombreamento periódico). Medido neste ciclo (arnês sintético no
nível de observação, sombra 0,5/45° offset 0,1 suavidade 0,01 +
dobra amplitude 0,2 f=5 θ=30°, ruído 2): o espacial+radial fica em
RMSE 22–26 sem leitura nas 3 verdades, e cada resgate isolado
recusa — o de sombra não modela a dobra, o de dobra não modela o
degrau. Com os dois termos nos parâmetros verdadeiros (oráculo) a
leitura volta pronta com RMSE 3,6–3,8: o modelo espacial já compõe
os dois fatores multiplicativamente (``unified_spatial_shading``),
faltava a busca dos parâmetros (θ, offset, suavidade) × (f, θ).

Busca alternada, sem grade conjunta (252 × 300 seria inviável):
grade de sombra na melhor combinação sem resgate — medido, a
semente do topo já é a borda verdadeira mesmo com a dobra presente
(RMSE de triagem ~16–18 contra ~19+ dos vizinhos) —, grade fina de
dobra com a sombra da semente fixa, refino da sombra com a dobra
fixa e refino final da dobra. Até 3 sementes de sombra separadas,
com parada antecipada quando uma acha a bacia (RMSE de triagem
≤5): no caso medido a primeira semente resolve em ~11 s
(identidade) a ~34 s (blend linear, ajuste duplo). Se nenhuma
semente acha a bacia, a triagem expande para as outras hipóteses
de alfa (semente do topo de cada uma), como nos resgates isolados.

Antes da triagem alternada, um portão de evidência dos dois
termos exige que as grades isoladas de sombra e de dobra
melhorem o radial de forma material sem nenhuma explicar a
foto sozinha: gamma+gradiente (razão de sombra 0,92) barra
em ~15 s de grades em vez de 312 s de triagem alternada +
expansão de alfa recusando (medido), e foto só com um termo
tem o topo da grade dele na bacia. Aceitação exige os
portões dos dois resgates isolados ao mesmo
tempo: pronto, RMSE ≤60% do radial, |a| ≥0,1 na sombra e amplitude
≥0,05 na dobra — foto só com dobra ou só com sombra não é aceita
aqui (o termo ausente fica abaixo do portão), sem marcador
inventado. Integrado à cascata ``unified_session`` como estágio
``shadow_wrinkle`` depois de ``shadow_gamma`` e antes do conjunto
local: quem resolve nos estágios isolados/com gamma não paga esta
triagem.

Com gamma de captura junto (0,65 medido), o resgate sem gamma
recusa mas os finalistas ficam perto dos parâmetros verdadeiros
(RMSE de triagem 9,43); varrer ln(gamma) sobre esses finalistas
(~2,5 s) acha o gamma (score penalizado 4,47 em gamma≈0,67) e a
classificação sombra+dobra na observação corrigida aceita
(RMSE 3,63 na correção exata). É o resgate conjunto
``classify_by_transform_shadow_wrinkle_gamma``: só roda se o sem
gamma tentou e recusou com finalistas (gamma+gradiente barra no
portão de evidência e não paga nada), só classifica a corrigida
se o score da varredura promete bacia, e aceita só com os
portões do resgate na corrigida + score penalizado ≤5 +
saturação da observação original ≤10%. Integrado à cascata como
estágio ``shadow_wrinkle_gamma`` após ``shadow_wrinkle``,
reaproveitando o veredito dele.

Evidência da ferramenta: D (local, sintética). Hipóteses seguem
E; ``native_ready=false``. Alvo: PPSA38500, 01.002.002, FW 13.60,
entrada 1019, controle 674 intacto, arte sintética.
"""

from __future__ import annotations

import argparse
import json
import math

from . import alpha_observation, observation_session, uv_orientation
from . import unified_gamma as ug
from . import unified_marker as um
from . import unified_shadow_edge as use
from . import unified_spatial_shading as uss
from . import unified_wrinkle_shading as uws

MIN_DEPTH = use.MIN_DEPTH
MIN_AMPLITUDE = uws.MIN_AMPLITUDE
READY_MAX_RMSE = 5.0
IMPROVEMENT_RATIO = 0.60
# Triagem conjunta bem-sucedida fica em RMSE ~3–4; acima de 5 a
# bacia provavelmente não foi achada nesta combinação/alfa.
BASIN_MAX_RMSE = 5.0
# Portão de evidência dos dois termos (medido): a grade de sombra
# isolada e a de dobra isolada têm de melhorar o radial de forma
# material sem nenhuma explicar a foto sozinha (topo > bacia).
# Combinado (0,3–0,5 × 0,12–0,2): razões sombra 0,51–0,88 e
# dobra 0,59–0,78. Gamma 0,65+gradiente: sombra 0,92 — sem o
# portão, a triagem alternada + expansão de alfa recusando
# custava 312 s; com ele, ~15 s de grades. Só dobra/só sombra
# têm o topo da grade do termo presente na bacia (2,3/2,9).
SHADOW_EVIDENCE_RATIO = 0.90
WRINKLE_EVIDENCE_RATIO = 0.85
# Varredura de gamma sobre os finalistas recusados (medido em
# sombra+dobra+gamma 0,65: melhor score penalizado 4,47; o
# primeiro finalista sozinho, 6,07). Acima do teto a corrigida
# não é classificada — sem pagar outra triagem alternada
# recusando por um gamma que não explica a foto.
GAMMA_LOG_GRID = tuple(round(-0.6 + 0.1 * i, 2) for i in range(13))
GAMMA_SCREEN_MAX_SCORE = 6.5


class UnifiedShadowWrinkleError(ValueError):
    """Observação inválida para o resgate sombra+dobra."""


def _check(condition, message):
    if not condition:
        raise UnifiedShadowWrinkleError(message)


def _ready(verdict) -> bool:
    dimensions = verdict["dimensions"]
    return bool(
        verdict["best"]["rmse"] <= READY_MAX_RMSE
        and dimensions["transform"]["resolved"]
        and dimensions["alpha"]["resolved"]
        and (dimensions["channel"]["resolved"]
             or verdict.get("channel_family_ambiguity")))


def degrade_shadow_wrinkle(observed_by_transform, depth=0.5,
                           shadow_angle_deg=45.0, offset=0.1,
                           softness=0.01, amplitude=0.2, freq=5.0,
                           wrinkle_angle_deg=30.0, phase=0.7,
                           noise=0.0, seed=1):
    """Degradação sintética: degrau de sombra × dobra periódica."""
    shadowed = use.degrade_shadow(
        observed_by_transform, depth=depth,
        angle_deg=shadow_angle_deg, offset=offset,
        softness=softness)
    return uws.degrade_wrinkle(
        shadowed, amplitude=amplitude, freq=freq,
        angle_deg=wrinkle_angle_deg, phase=phase, noise=noise,
        seed=seed)


def _screen_one(observed_by_transform, plain, wrinkle=None,
                shadow=None, alpha=None):
    """RMSE de uma combinação reajustada com sombra e/ou dobra."""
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
    sources = [rgba for _group, _name, _box, rgba in um.REGIONS]
    samples = [(um.apply_channel(channel, rgba[:3]), rgba[3])
               for rgba in sources]
    if alpha == "alpha_blend_linear":
        _srgb_rmse, srgb_fit = uss._fit_spatial_affine(
            samples, flat, "alpha_blend_srgb", positions, True,
            wrinkle=wrinkle_basis, shadow=shadow_basis)
        return uss._fit_spatial_blend_linear(
            samples, flat, positions, srgb_fit, True,
            wrinkle=wrinkle_basis, shadow=shadow_basis)
    return uss._fit_spatial_affine(
        samples, flat, alpha, positions, True,
        wrinkle=wrinkle_basis, shadow=shadow_basis)


def _shadow_seeds(observed_by_transform, plain, alpha=None,
                  limit=3):
    """Sementes de sombra separadas da grade, melhor primeiro."""
    scored = []
    for angle in use.SCREEN_ANGLES:
        for offset in use.SCREEN_OFFSETS:
            for softness in use.SCREEN_SOFTNESS:
                rmse, _fit = _screen_one(
                    observed_by_transform, plain,
                    shadow=(angle, round(offset, 3), softness),
                    alpha=alpha)
                scored.append((rmse, angle, round(offset, 3),
                               softness))
    scored.sort()
    seeds = []
    for rmse, angle, offset, softness in scored:
        if all(min(abs(angle - a), 360 - abs(angle - a)) >= 30
               or abs(offset - o) >= 0.2
               for _r, a, o, _s in seeds):
            seeds.append((rmse, angle, offset, softness))
        if len(seeds) >= limit:
            break
    return seeds


def _refine_wrinkle(observed_by_transform, plain, shadow, freq0,
                    angle0, alpha=None):
    """Refino local (f ±0,25 passo 0,05; θ ±15° passo 3°)."""
    refined = []
    for step_f in range(-5, 6):
        freq = round(freq0 + 0.05 * step_f, 3)
        if freq < 0.5:
            continue
        for step_a in range(-5, 6):
            angle = (angle0 + 3.0 * step_a) % 180
            rmse, _fit = _screen_one(
                observed_by_transform, plain,
                wrinkle=(freq, angle), shadow=shadow, alpha=alpha)
            refined.append((rmse, freq, angle))
    refined.sort()
    return refined[0]


def _refine_shadow(observed_by_transform, plain, wrinkle, angle0,
                   offset0, softness0, alpha=None):
    """Refino (θ, offset) e da suavidade com a dobra fixa."""
    refined = []
    for step_a in range(-3, 4):
        angle = (angle0 + 5.0 * step_a) % 360
        for step_o in range(-4, 5):
            offset = round(offset0 + 0.025 * step_o, 4)
            if not -0.75 <= offset <= 0.75:
                continue
            rmse, _fit = _screen_one(
                observed_by_transform, plain, wrinkle=wrinkle,
                shadow=(angle, offset, softness0), alpha=alpha)
            refined.append((rmse, angle, offset, softness0))
    refined.sort()
    _rmse, angle, offset, _soft = refined[0]
    for softness in use.REFINE_SOFTNESS:
        for delta in (-0.1, -0.05, 0.0, 0.05, 0.1):
            shifted = round(offset + delta, 4)
            if not -0.75 <= shifted <= 0.75:
                continue
            rmse, _fit = _screen_one(
                observed_by_transform, plain, wrinkle=wrinkle,
                shadow=(angle, shifted, softness), alpha=alpha)
            refined.append((rmse, angle, shifted, softness))
    refined.sort()
    return refined[0]


def _alternate(observed_by_transform, plain, shadow_seed,
               alpha=None):
    """Grade de dobra na semente + refinos alternados sombra/dobra.

    Devolve ``(rmse_triagem, (freq, ângulo), (θ, offset, suav.))``.
    """
    _seed_rmse, angle, offset, softness = shadow_seed
    shadow = (angle, offset, softness)
    scored = []
    for freq in uws.SCREEN_FREQS:
        for wrinkle_angle in uws.SCREEN_ANGLES:
            rmse, _fit = _screen_one(
                observed_by_transform, plain,
                wrinkle=(freq, wrinkle_angle), shadow=shadow,
                alpha=alpha)
            scored.append((rmse, freq, wrinkle_angle))
    scored.sort()
    # A bacia da dobra é estreita fora da grade (medido: verdade
    # f=4,7/θ=52° com semente de sombra vizinha, os pontos da
    # grade (4,75, 45°/60°) ficam em RMSE 9,7–11,3 e um candidato
    # espúrio (3,75, 105°) vence a grade com 8,2, enquanto o
    # refino em torno de (4,5, 60°) alcança a bacia). Refina até
    # 4 candidatos separados da grade, parando ao achar a bacia.
    candidates = []
    for _rmse, freq, wrinkle_angle in scored:
        if all(abs(freq - f) >= 0.5
               or min(abs(wrinkle_angle - a),
                      180 - abs(wrinkle_angle - a)) >= 30
               for f, a in candidates):
            candidates.append((freq, wrinkle_angle))
        if len(candidates) >= 4:
            break
    refined = []
    for freq, wrinkle_angle in candidates:
        candidate = _refine_wrinkle(
            observed_by_transform, plain, shadow, freq,
            wrinkle_angle, alpha=alpha)
        refined.append(candidate)
        if candidate[0] <= BASIN_MAX_RMSE:
            break
    refined.sort()
    _rmse, freq, wrinkle_angle = refined[0]
    _rmse, angle, offset, softness = _refine_shadow(
        observed_by_transform, plain, (freq, wrinkle_angle),
        angle, offset, softness, alpha=alpha)
    shadow = (angle, offset, softness)
    rmse, freq, wrinkle_angle = _refine_wrinkle(
        observed_by_transform, plain, shadow, freq, wrinkle_angle,
        alpha=alpha)
    # Rodadas extras de alternância só enquanto fora da bacia e
    # melhorando: cada refino desloca o ótimo do outro termo.
    for _round in range(2):
        if rmse <= BASIN_MAX_RMSE:
            break
        _rmse, angle, offset, softness = _refine_shadow(
            observed_by_transform, plain, (freq, wrinkle_angle),
            angle, offset, softness, alpha=alpha)
        shadow = (angle, offset, softness)
        improved, freq, wrinkle_angle = _refine_wrinkle(
            observed_by_transform, plain, shadow, freq,
            wrinkle_angle, alpha=alpha)
        if improved >= rmse - 0.01:
            rmse = min(rmse, improved)
            break
        rmse = improved
    return rmse, (freq, wrinkle_angle), shadow


def screen_shadow_wrinkle(observed_by_transform, plain,
                          seeds=None) -> list:
    """Triagem alternada sombra→dobra→sombra→dobra.

    Devolve finalistas ``[(rmse_triagem, (freq, ângulo),
    (θ, offset, suavidade)), ...]`` melhor primeiro, com parada
    antecipada na bacia e expansão de alfa se ela não aparece.
    """
    finalists = []
    for seed in (seeds or _shadow_seeds(observed_by_transform,
                                        plain)):
        finalists.append(_alternate(observed_by_transform, plain,
                                    seed))
        if finalists[-1][0] <= BASIN_MAX_RMSE:
            break
    finalists.sort()
    if finalists[0][0] > BASIN_MAX_RMSE:
        # A melhor combinação sem resgate pode vir com o alfa
        # errado (como nos resgates isolados); expande para as
        # outras hipóteses de alfa. Sonda barata primeiro (grade
        # de sombra + grade de dobra na semente, sem refinos):
        # só alterna completo se a sonda promete bacia.
        for alpha in alpha_observation.HYPOTHESES:
            if alpha == plain["best"]["alpha"]:
                continue
            seed = _shadow_seeds(observed_by_transform, plain,
                                 alpha=alpha, limit=1)[0]
            shadow = (seed[1], seed[2], seed[3])
            probe = min(
                _screen_one(observed_by_transform, plain,
                            wrinkle=(freq, angle), shadow=shadow,
                            alpha=alpha)[0]
                for freq in uws.SCREEN_FREQS
                for angle in uws.SCREEN_ANGLES)
            if probe > 2 * BASIN_MAX_RMSE:
                continue
            candidate = _alternate(observed_by_transform, plain,
                                   seed, alpha=alpha)
            finalists.append(candidate)
            if candidate[0] <= BASIN_MAX_RMSE:
                break
        finalists.sort()
    return finalists[:3]


def classify_by_transform_shadow_wrinkle(observed_by_transform,
                                         plain=None) -> dict:
    """Espacial+radial; se não pronto, resgate sombra+dobra.

    ``plain`` permite reaproveitar o veredito radial já calculado
    (a cascata de ``unified_session`` o tem em mãos).
    """
    _check(isinstance(observed_by_transform, dict)
           and set(observed_by_transform)
           == set(uv_orientation.TRANSFORMS),
           "Observação deve trazer as 8 transformações candidatas.")
    if plain is None:
        plain = uss.classify_by_transform(observed_by_transform,
                                          radial=True)
    if _ready(plain):
        plain["shadow_wrinkle_rescue"] = {"attempted": False,
                                          "reason": "plain_ready"}
        return plain
    seeds = _shadow_seeds(observed_by_transform, plain)
    wrinkle_top = min(
        _screen_one(observed_by_transform, plain,
                    wrinkle=(freq, angle))[0]
        for freq in uws.SCREEN_FREQS
        for angle in uws.SCREEN_ANGLES)
    plain_rmse = plain["best"]["rmse"]
    evidence = {
        "shadow_ratio": round(seeds[0][0] / plain_rmse, 3),
        "wrinkle_ratio": round(wrinkle_top / plain_rmse, 3),
        "shadow_grid_top": round(seeds[0][0], 3),
        "wrinkle_grid_top": round(wrinkle_top, 3),
    }
    if not (evidence["shadow_ratio"] <= SHADOW_EVIDENCE_RATIO
            and evidence["wrinkle_ratio"] <= WRINKLE_EVIDENCE_RATIO
            and seeds[0][0] > BASIN_MAX_RMSE
            and wrinkle_top > BASIN_MAX_RMSE):
        plain["shadow_wrinkle_rescue"] = {
            "attempted": False,
            "reason": "two_term_evidence_missing",
            "evidence": evidence,
        }
        return plain
    finalists = screen_shadow_wrinkle(observed_by_transform, plain,
                                      seeds=seeds)
    attempts = []
    best = None
    for screen_rmse, wrinkle, shadow in finalists:
        verdict = uss.classify_by_transform(
            observed_by_transform, radial=True, wrinkle=wrinkle,
            shadow=shadow)
        attempts.append({
            "freq": wrinkle[0], "wrinkle_angle_deg": wrinkle[1],
            "shadow_angle_deg": shadow[0], "offset": shadow[1],
            "softness": shadow[2],
            "screen_rmse": round(screen_rmse, 3),
            "rmse": verdict["best"]["rmse"],
            "ready": _ready(verdict),
            "amplitude": verdict["fit"]["wrinkle_amplitude"],
            "shadow_a": verdict["fit"]["shadow_a"],
        })
        if best is None or verdict["best"]["rmse"] < \
                best["best"]["rmse"]:
            best = verdict
    accepted = bool(
        best is not None and _ready(best)
        and best["best"]["rmse"]
        <= IMPROVEMENT_RATIO * plain["best"]["rmse"]
        and abs(best["fit"]["shadow_a"]) >= MIN_DEPTH
        and best["fit"]["wrinkle_amplitude"] >= MIN_AMPLITUDE)
    rescue = {
        "attempted": True,
        "evidence": evidence,
        "plain_rmse": plain["best"]["rmse"],
        "finalists": attempts,
        "accepted": accepted,
    }
    if accepted:
        best["shadow_wrinkle_rescue"] = rescue
        best["method"] = "spatial_radial_shadow_wrinkle_rescue"
        return best
    plain["shadow_wrinkle_rescue"] = rescue
    return plain


def screen_shadow_wrinkle_gamma(observed_by_transform, plain,
                                finalists) -> list:
    """Varredura de ln(gamma) sobre os finalistas recusados.

    Devolve ``[(score, rmse_triagem, ln_gamma, dobra, sombra,
    alfa), ...]`` melhor primeiro; score inclui a penalidade de
    gamma de ``unified_gamma``. Refina o vencedor em ±0,05 e
    ±0,025. Varre também as hipóteses de alfa: com gamma >1 o
    radial escolhe alfa errado (medido gamma 1,3: plain
    ``alpha_premultiplied`` vs. verdade ``alpha_blend_srgb``) e
    a varredura presa ao alfa do plain nunca promete bacia
    (score 12,288) mesmo corrigindo o gamma exato (oráculo
    3,683 no alfa certo, 12,452 no do plain). A aceitação não
    muda: quem decide é a classificação completa da corrigida.
    """
    scored = []
    for attempt in finalists:
        wrinkle = (attempt["freq"], attempt["wrinkle_angle_deg"])
        shadow = (attempt["shadow_angle_deg"], attempt["offset"],
                  attempt["softness"])
        for alpha in alpha_observation.HYPOTHESES:
            for log_gamma in GAMMA_LOG_GRID:
                corrected = ug.apply_gamma(observed_by_transform,
                                           math.exp(-log_gamma))
                rmse, _fit = _screen_one(corrected, plain,
                                         wrinkle=wrinkle,
                                         shadow=shadow,
                                         alpha=alpha)
                scored.append((rmse + ug.GAMMA_PENALTY
                               * abs(log_gamma), rmse, log_gamma,
                               wrinkle, shadow, alpha))
    scored.sort(key=lambda row: row[0])
    for step in (0.05, 0.025):
        _score, _rmse, log_gamma, wrinkle, shadow, alpha = scored[0]
        for delta in (-step, step):
            candidate = round(log_gamma + delta, 4)
            corrected = ug.apply_gamma(observed_by_transform,
                                       math.exp(-candidate))
            rmse, _fit = _screen_one(corrected, plain,
                                     wrinkle=wrinkle,
                                     shadow=shadow, alpha=alpha)
            scored.append((rmse + ug.GAMMA_PENALTY
                           * abs(candidate), rmse, candidate,
                           wrinkle, shadow, alpha))
        scored.sort(key=lambda row: row[0])
    return scored


def classify_by_transform_shadow_wrinkle_gamma(
        observed_by_transform, plain=None,
        shadow_wrinkle_verdict=None) -> dict:
    """Sombra+dobra; se recusar, resgate conjunto com gamma.

    Só roda sobre finalistas de uma triagem alternada que tentou
    e recusou: foto barrada no portão de evidência (ex.:
    gamma+gradiente) ou já aceita sem gamma não paga a
    varredura. A observação corrigida pelo gamma vencedor só é
    classificada se o score da varredura promete bacia
    (≤ ``GAMMA_SCREEN_MAX_SCORE``); aceitação exige o resgate
    aceito na corrigida, pronto, RMSE ≤60% do radial original,
    score penalizado ≤5 e saturação da observação **original**
    ≤10% — senão vale o veredito sem gamma, sem marcador
    inventado. ``shadow_wrinkle_verdict`` reaproveita o estágio
    já calculado na cascata, sem repetir a triagem alternada.
    """
    if shadow_wrinkle_verdict is not None:
        verdict = shadow_wrinkle_verdict
    else:
        verdict = classify_by_transform_shadow_wrinkle(
            observed_by_transform, plain=plain)
    rescue = verdict.get("shadow_wrinkle_rescue", {})
    if rescue.get("accepted"):
        verdict["shadow_wrinkle_gamma_rescue"] = {
            "attempted": False, "reason": "shadow_wrinkle_accepted"}
        return verdict
    if not rescue.get("attempted") or not rescue.get("finalists"):
        verdict["shadow_wrinkle_gamma_rescue"] = {
            "attempted": False,
            "reason": rescue.get("reason",
                                 "shadow_wrinkle_not_attempted")}
        return verdict
    plain = verdict
    scored = screen_shadow_wrinkle_gamma(
        observed_by_transform, plain, rescue["finalists"])
    score, screen_rmse, log_gamma, wrinkle, shadow, alpha = scored[0]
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
        "accepted": False,
    }
    if score > GAMMA_SCREEN_MAX_SCORE:
        gamma_rescue["reason"] = "gamma_screen_above_basin_gate"
        plain["shadow_wrinkle_gamma_rescue"] = gamma_rescue
        return plain
    corrected = ug.apply_gamma(observed_by_transform,
                               math.exp(-log_gamma))
    candidate = classify_by_transform_shadow_wrinkle(corrected)
    candidate_score = (candidate["best"]["rmse"]
                       + ug.GAMMA_PENALTY * abs(log_gamma))
    saturated_original = use._original_saturated_fraction(
        observed_by_transform, candidate["best"]["transform"])
    gamma_rescue.update({
        "rmse": candidate["best"]["rmse"],
        "score": round(candidate_score, 3),
        "ready": _ready(candidate),
        "saturated_fraction_original": round(
            saturated_original, 3),
    })
    accepted = bool(
        candidate.get("shadow_wrinkle_rescue", {}).get("accepted")
        and _ready(candidate)
        and candidate["best"]["rmse"]
        <= IMPROVEMENT_RATIO * plain["best"]["rmse"]
        and candidate_score <= READY_MAX_RMSE
        and saturated_original <= uss.MAX_SATURATED_FRACTION)
    gamma_rescue["accepted"] = accepted
    if accepted:
        candidate["shadow_wrinkle_gamma_rescue"] = gamma_rescue
        candidate["gamma_estimate"] = round(math.exp(log_gamma), 4)
        candidate["saturated_fraction_original"] = round(
            saturated_original, 3)
        candidate["method"] = (
            "spatial_radial_shadow_wrinkle_gamma_rescue")
        return candidate
    plain["shadow_wrinkle_gamma_rescue"] = gamma_rescue
    return plain


def classify_photo(image, quad) -> dict:
    """Amostragem em perspectiva + espacial/radial/sombra+dobra."""
    observed = {t: um.sample_unified(image, quad, t)
                for t in uv_orientation.TRANSFORMS}
    verdict = classify_by_transform_shadow_wrinkle(observed)
    verdict["method"] = "perspective_" + verdict.get(
        "method", "spatial_radial")
    return verdict


def evaluate_photo(image, quad, provenance) -> dict:
    """Sessão de uma foto só, robusta a sombra+dobra."""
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


HARNESS_TRUTHS = use.HARNESS_TRUTHS
HARNESS_CASES = (
    ("sombra_0.5_45+dobra_0.2_f5_30", {}),
    ("sombra_0.4_38+dobra_0.18_f4.7_52_fora_da_grade", {
        "depth": 0.4, "shadow_angle_deg": 38.0, "offset": 0.07,
        "softness": 0.02, "amplitude": 0.18, "freq": 4.7,
        "wrinkle_angle_deg": 52.0}),
)


def shadow_wrinkle_report() -> dict:
    """Arnês: verdades × sombra+dobra, sem/com resgate conjunto."""
    rows = []
    for truth in HARNESS_TRUTHS:
        simulated = um.simulate_by_transform(*truth)
        for name, kwargs in HARNESS_CASES:
            observed = degrade_shadow_wrinkle(
                simulated, noise=2.0, **kwargs)
            plain = uss.classify_by_transform(observed, radial=True)
            verdict = classify_by_transform_shadow_wrinkle(
                observed, plain=plain)
            judged = uss._judge(truth, verdict)
            rows.append({
                "truth": list(truth),
                "case": name,
                "plain_rmse": plain["best"]["rmse"],
                "plain_ready": _ready(plain),
                "rmse": verdict["best"]["rmse"],
                "ready": _ready(verdict),
                "accepted": verdict["shadow_wrinkle_rescue"]
                ["accepted"],
                "judged": judged,
                "amplitude": verdict["fit"].get(
                    "wrinkle_amplitude"),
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


def shadow_wrinkle_gamma_report(truths=HARNESS_TRUTHS[:1],
                                gammas=(0.65,)) -> dict:
    """Arnês sombra+dobra+gamma (custa minutos por caso: o sem
    gamma recusa com expansão de alfa antes da varredura)."""
    rows = []
    for truth in truths:
        simulated = um.simulate_by_transform(*truth)
        for gamma in gammas:
            observed = ug.apply_gamma(
                degrade_shadow_wrinkle(simulated, noise=2.0), gamma)
            verdict = classify_by_transform_shadow_wrinkle_gamma(
                observed)
            rescue = verdict["shadow_wrinkle_gamma_rescue"]
            rows.append({
                "truth": list(truth), "gamma": gamma,
                "plain_rmse": rescue.get("plain_rmse"),
                "rmse": verdict["best"]["rmse"],
                "ready": _ready(verdict),
                "accepted": rescue["accepted"],
                "gamma_estimate": verdict.get("gamma_estimate"),
                "score": rescue.get("score"),
                "screen_score": rescue.get("screen_score"),
                "gamma_screen": rescue.get("gamma_screen"),
                "alpha_screen": rescue.get("alpha_screen"),
                "judged": uss._judge(truth, verdict),
            })
    return {
        "target": um.TARGET, "rows": rows,
        "ready_after": sum(r["ready"] for r in rows),
        "wrong": sum(1 for r in rows
                     if "WRONG" in r["judged"].values()),
        "evidence": "D", "native_ready": False,
    }


def to_markdown(report=None, gamma_report=None) -> str:
    report = report or shadow_wrinkle_report()
    lines = [
        "# Resgate conjunto sombra+dobra do marcador unificado",
        "",
        ("Evidência D (ferramenta local, arte sintética). Metade da "
         "peça na sombra (degrau de iluminação) e dobras do tecido "
         "(sombreamento periódico) coexistem na foto real; medido, "
         "o espacial+radial fica em RMSE 22–26 sem leitura e cada "
         "resgate isolado recusa, enquanto os dois termos juntos "
         "nos parâmetros verdadeiros leem prontos (RMSE 3,6–3,8). "
         "A busca é alternada — grade de sombra (a semente do topo "
         "já é a borda verdadeira mesmo com a dobra presente), "
         "grade fina de dobra com a sombra fixa, refinos alternados "
         "— com parada antecipada na bacia e expansão de alfa se "
         "ela não aparece. Aceitação exige os dois portões ao "
         "mesmo tempo (pronto, RMSE ≤60% do radial, |a| ≥0,1, "
         "amplitude ≥0,05): foto só com dobra ou só com sombra "
         "não é aceita aqui. Com gamma de captura junto, o sem "
         "gamma recusa com finalistas perto da verdade; varrer "
         "ln(gamma) sobre eles (~2,5 s) acha o gamma e a "
         "observação corrigida aceita nos mesmos portões + "
         "score penalizado ≤5 e saturação original ≤10% "
         "(sombra+dobra+gamma 0,65 medido: gamma estimado "
         "0,6703, RMSE 3,637, score 4,437). A varredura também "
         "percorre as hipóteses de alfa: com gamma 1,3 o radial "
         "escolhe alfa errado e preso a ele o score era 12,288 "
         "sem prometer bacia; varrendo o alfa, gamma estimado "
         "1,3165, RMSE 3,599, score 4,149, zero WRONG — e o "
         "mesmo gamma 1,3 aceita nas outras duas verdades do "
         "arnês (rot90/blend_linear: gamma 1,284, RMSE 3,696, "
         "score 4,196, 382 s; flip/alpha_ignored: gamma 1,284, "
         "RMSE 3,884, score 4,384, 151 s)."),
        "",
        (f"Arnês: {report['ready_plain']}/{len(report['rows'])} "
         f"prontos sem resgate, {report['ready_after']}/"
         f"{len(report['rows'])} com o resgate conjunto, "
         f"{report['wrong']} WRONG."),
        "",
        ("| Verdade | Caso | RMSE radial | RMSE resgate | Pronto | "
         "Amplitude | shadow_a | Julgamento |"),
        "|---|---|---:|---:|---|---:|---:|---|",
    ]
    for row in report["rows"]:
        lines.append(
            f"| {'/'.join(row['truth'])} | {row['case']} | "
            f"{row['plain_rmse']} | {row['rmse']} | "
            f"{'sim' if row['ready'] else 'não'} | "
            f"{row['amplitude']} | {row['shadow_a']} | "
            f"{row['judged']} |")
    if gamma_report is not None:
        lines += [
            "",
            (f"Arnês sombra+dobra+gamma: "
             f"{gamma_report['ready_after']}/"
             f"{len(gamma_report['rows'])} prontos com o resgate "
             f"conjunto com gamma, {gamma_report['wrong']} WRONG."),
            "",
            ("| Verdade | Gamma | RMSE radial | RMSE resgate | "
             "Gamma estimado | Score | Pronto | Julgamento |"),
            "|---|---:|---:|---:|---:|---:|---|---|",
        ]
        for row in gamma_report["rows"]:
            lines.append(
                f"| {'/'.join(row['truth'])} | {row['gamma']} | "
                f"{row['plain_rmse']} | {row['rmse']} | "
                f"{row['gamma_estimate']} | {row['score']} | "
                f"{'sim' if row['ready'] else 'não'} | "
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
                        help="imprime docs/UNIFIED_SHADOW_WRINKLE.md")
    args = parser.parse_args()
    if args.report:
        print(to_markdown())
    else:
        observed = um.simulate_by_transform(
            "identity", "slot4_direct_rgb", "alpha_blend_srgb")
        print(json.dumps(
            classify_by_transform_shadow_wrinkle(observed),
            indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
