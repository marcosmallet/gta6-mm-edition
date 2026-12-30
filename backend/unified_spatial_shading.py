"""Sombreamento espacial do marcador unificado: gradiente de luz.

Os classificadores anteriores (``unified_marker`` escalar,
``unified_capture_robustness`` ganho/offset por canal,
``unified_gamma`` gamma conjunto) tratam a captura como
fotometricamente uniforme sobre os 22 patches. Numa observação real
a estampa está sobre um torso curvo sob luz direcional: o fator de
sombreamento varia ao longo da peça. Medido neste ciclo (arnês
sintético, fator ``1 + gx·(u−½) + gy·(v−½)`` nas coordenadas do
quadrilátero): um gradiente moderado (gx=0,4, gy=0,2; fator
≈0,7–1,1 nos cantos) já deixa alfa/canal sem resolução em 4 dos 7
casos no classificador por canal, e gx=0,8/gy=0,4 recusa
(``incompatible``) 6 de 7 — sem nenhuma dimensão errada resolvida,
mas também sem leitura.

Este módulo ajusta, por combinação das 560, um gradiente de luz
**compartilhado** entre os canais sobre o compósito
(canal → alfa sobre a base → gradiente espacial → ganho/offset da
câmera), por alternância de mínimos quadrados:

- dado o gradiente, o ajuste por canal continua linear exato
  (linhas escaladas pelo fator espacial de cada patch);
- dados ganho/offset/base, o gradiente é uma regressão linear
  agrupada dos três canais;
- ``alpha_blend_linear`` alterna também a base, como no módulo
  robusto;
- penalidade pequena por ``gx² + gy²`` (não inventar gradiente em
  captura uniforme) e portões de plausibilidade herdados (ganho,
  razão entre ganhos, offset, base) mais fator espacial positivo
  nos cantos.

Um gradiente **por canal** livre foi medido e rejeitado: 7
parâmetros/canal com posições correlacionadas ao layout imitam
hipóteses de canal (grayscale × direto empatam em RMSE 0 em captura
limpa) e colapsam as margens. O gradiente compartilhado (2
parâmetros) não: as degenerescências conhecidas (direto × tint,
mono) seguem as únicas, e transformação/alfa resolvem com margem.

Limite honesto — saturação: gradiente forte empurra patches claros
para o teto de 255 e o recorte destrói informação (a gx=1,2 o alfa
premultiplicado era lido como blend sRGB resolvido). Mascarar os
valores saturados foi medido e piora (remove justamente patches
discriminantes e cria degenerescências novas). Em vez disso, se
mais de 10% dos valores amostrados na melhor transformação estão
saturados (≥254), o veredito é rebaixado para ``ambiguous`` sem
dimensão resolvida: exposição sem recorte é requisito da captura,
não algo que o ajuste deva inventar.

Evidência da ferramenta: D (local, sintética). Hipóteses seguem E;
``native_ready=false``. Alvo: PPSA38500, 01.002.002, FW 13.60,
entrada 1019, controle 674 intacto, arte sintética.
"""

from __future__ import annotations

import argparse
import json
import math
import random

from . import (
    alpha_observation,
    channel_observation,
    observation_session,
    uv_orientation,
)
from . import unified_capture_robustness as ucr
from . import unified_marker as um

MAX_RMSE = um.MAX_RMSE
MIN_MARGIN = um.MIN_MARGIN
MIN_DYNAMIC_RANGE = um.MIN_DYNAMIC_RANGE
GRADIENT_PENALTY = 1.5       # RMSE por (gx² + gy²) assumido
GRADIENT_LIMIT = 1.6
RADIAL_PENALTY = 0.75       # RMSE por k² assumido (termo radial)
RADIAL_LIMIT = 2.0
MIN_CORNER_FACTOR = 0.1
MAX_CORNER_FACTOR = 2.2
LOCAL_PENALTY = 1.5          # RMSE por s² + (A/60)² assumidos
LOCAL_SHADOW_LIMIT = 0.95    # s: fração de sombra no centro do blob
LOCAL_BRIGHTEN_LIMIT = -1.0  # s negativo: clareamento multiplicativo
LOCAL_AMP_LIMIT = 140.0      # A: brilho especular aditivo (0–255)
WRINKLE_PENALTY = 20.0       # RMSE por (a² + b²) assumidos (dobra)
WRINKLE_LIMIT = 0.45         # amplitude máxima de cada coeficiente
SHADOW_PENALTY = 6.0         # RMSE por a² assumido (borda de sombra)
SHADOW_MIN = -0.85           # a: lado sombreado até 15% da luz
SHADOW_MAX = 1.0             # a positivo: mancha de sol
# Sobre-relaxação da alternância com termo local (19/12/2026): o
# bloco espacial e o bloco ganho/base são bilineares e a alternância
# simples converge devagar demais — no caso gamma 0,5 + sombra 0,7,
# 10 rodadas paravam em RMSE bruto 3,86 com o modelo exato em ~0, e
# a margem do alfa ficava em 2,41 (portão 6). Resolver s e A juntos
# na regressão agrupada e extrapolar o passo espacial por 1,5 leva
# o mesmo caso a 0,65 nas mesmas 10 rodadas, sem inflar o rival
# (premultiplicado 8,60 × 8,55 convergido). Salvaguarda: se uma
# rodada piorar o RMSE, vale o melhor retrato anterior.
LOCAL_RELAXATION = 1.5
SATURATION_LEVEL = 254.0
MAX_SATURATED_FRACTION = 0.10
CHANNEL_FAMILIES = ucr.CHANNEL_FAMILIES


class UnifiedSpatialError(ValueError):
    """Observação inválida para o classificador espacial."""


def _check(condition, message):
    if not condition:
        raise UnifiedSpatialError(message)


def _positions(transform):
    """Posições (u−½, v−½) dos centros colocados pela candidata."""
    return [(u - 0.5, v - 0.5) for u, v in um.placed_centers(transform)]


def _wrinkle_basis(positions, freq, angle_deg):
    """Base (seno, cosseno) da dobra periódica do tecido.

    Dobras de tecido sobre o torso produzem sombreamento periódico
    ao longo de uma direção: fator ``1 + a·sen(2πf·d) + b·cos(2πf·d)``
    com ``d = x·cosθ + y·senθ`` nas coordenadas do quadrilátero
    (21/12/2026). Dados (f, θ) é linear em (a, b) e compõe
    multiplicativamente com o espacial e os termos locais, como a
    sombra da dobra escurece a luz que já varia.
    """
    theta = math.radians(angle_deg)
    cos_t, sin_t = math.cos(theta), math.sin(theta)
    sins, coss = [], []
    for x, y in positions:
        phase = 2 * math.pi * freq * (x * cos_t + y * sin_t)
        sins.append(math.sin(phase))
        coss.append(math.cos(phase))
    return sins, coss


def _shadow_basis(positions, angle_deg, offset, softness):
    """Base sigmoide da borda de sombra (21/12/2026).

    Uma borda de sombra de verdade (sol pela janela, sombra do
    braço/parede sobre o torso) é um degrau suavizado ao longo de
    uma reta: fator ``1 + a·σ((d − offset)/softness)``, com
    ``d = x·cosθ + y·senθ`` e ``a < 0`` no lado sombreado. Medido:
    degrau de profundidade 0,3 já deixa o espacial+radial em
    RMSE ~10 ambíguo e 0,5 em ~15-20 — gradiente/radial/blob
    gaussiano não representam um degrau. Dados (θ, offset,
    softness) é linear em ``a`` e compõe multiplicativamente.
    """
    theta = math.radians(angle_deg)
    cos_t, sin_t = math.cos(theta), math.sin(theta)
    basis = []
    for x, y in positions:
        z = (x * cos_t + y * sin_t - offset) / softness
        basis.append(1.0 / (1.0 + math.exp(-max(-60.0, min(60.0, z)))))
    return basis


def _factors(positions, gx, gy, k=0.0, local_w=None, local_s=0.0,
             local_w2=None, local_s2=0.0, wrinkle=None,
             wrinkle_a=0.0, wrinkle_b=0.0, shadow=None,
             shadow_a=0.0):
    # O termo local compõe multiplicativamente com o espacial
    # (20/12/2026, ciclo 14:53): numa foto real a sombra da dobra
    # escurece a luz que já varia pelo gradiente/radial, ou seja
    # fator = espacial × (1 − s·w), não espacial − s·w. O modelo
    # aditivo deixava resíduo sistemático quando os dois coexistem
    # (gradiente 0,4/−0,3 + radial 0,5 + sombra 0,7 + gamma 0,65:
    # oráculo no centro/gamma verdadeiros com RMSE bruto 2,63 sem
    # ruído e margem de alfa 5,80, abaixo do portão 6).
    # Segundo termo local (20/12/2026, ciclo 16:53): sombra de
    # dobra e ponto quente do flash coexistem na mesma foto; os
    # dois fatores compõem multiplicativamente entre si e com o
    # espacial. Com um termo só o oráculo nos centros verdadeiros
    # ficava em RMSE ~16-18 (sombra 0,7 + brilho 80 em cantos
    # opostos, gamma 0,65) — sem leitura de alfa.
    return [(1.0 + gx * x + gy * y - k * (x * x + y * y))
            * (1.0 - (local_s * local_w[i] if local_w else 0.0))
            * (1.0 - (local_s2 * local_w2[i] if local_w2 else 0.0))
            * (1.0 + (wrinkle_a * wrinkle[0][i]
                      + wrinkle_b * wrinkle[1][i] if wrinkle else 0.0))
            * (1.0 + (shadow_a * shadow[i] if shadow else 0.0))
            for i, (x, y) in enumerate(positions)]


def _local_weights(positions, center, sigma):
    """Base gaussiana da luz local nas posições dos patches."""
    cx, cy = center
    return [math.exp(-((x - cx) ** 2 + (y - cy) ** 2)
                     / (2 * sigma * sigma)) for x, y in positions]


def _clamp_params(params):
    gx, gy, k = params[:3]
    clamped = [
        max(-GRADIENT_LIMIT, min(GRADIENT_LIMIT, gx)),
        max(-GRADIENT_LIMIT, min(GRADIENT_LIMIT, gy)),
        max(-RADIAL_LIMIT, min(RADIAL_LIMIT, k)),
    ]
    padded = list(params) + [0.0] * 9
    for local_s, local_amp in ((padded[3], padded[4]),
                               (padded[5], padded[6])):
        clamped += [
            max(LOCAL_BRIGHTEN_LIMIT,
                min(LOCAL_SHADOW_LIMIT, local_s)),
            max(0.0, min(LOCAL_AMP_LIMIT, local_amp)),
        ]
    clamped += [max(-WRINKLE_LIMIT, min(WRINKLE_LIMIT, padded[7])),
                max(-WRINKLE_LIMIT, min(WRINKLE_LIMIT, padded[8]))]
    clamped += [max(SHADOW_MIN, min(SHADOW_MAX, padded[9]))]
    return clamped


def _amp_terms(local_w, local_w2, params):
    """Brilho aditivo total por patch (soma dos termos locais)."""
    count = len(local_w or local_w2 or [])
    return [((params[4] * local_w[i]) if local_w else 0.0)
            + ((params[6] * local_w2[i]) if local_w2 else 0.0)
            for i in range(count)]


def _relax(params, solved, omega):
    """Passo espacial extrapolado (omega=1 é a alternância simples)."""
    return _clamp_params(
        [p + omega * (q - p) for p, q in zip(params, solved,
                                              strict=True)])


def _solve_gradient(composite, offsets, observed, positions,
                    radial=False, local_w=None, current=None,
                    local_w2=None, wrinkle=None, shadow=None):
    """Regressão agrupada do sombreamento compartilhado.

    O fator é espacial × (1 − s·w) (ver ``_factors``), bilinear em
    (gx, gy, k) × s; a regressão é a linearização em torno dos
    parâmetros atuais da alternância (``current``):

        obs − offset = comp·[C + (gx·x + gy·y − k·(x²+y²))·L₁·L₂
            − s₁·w₁·espacial₀·L₂ − s₂·w₂·espacial₀·L₁]
            + A₁·w₁ + A₂·w₂,
        C = L₁·L₂ + espacial₀·(s₁₀·w₁·L₂ + s₂₀·w₂·L₁)

    que no ponto atual reproduz o fator exato e, com parâmetros
    atuais nulos, reduz à regressão aditiva original. O termo
    radial (vinheta/curvatura) só entra com ``radial=True`` e os
    termos locais (sombra multiplicativa e brilho aditivo, ambos
    gaussianos) com ``local_w``/``local_w2``. s e A de cada termo
    são resolvidos **juntos**: separados, são fortemente
    correlacionados e a alternância arrasta (ver
    ``LOCAL_RELAXATION``).
    """
    params0 = list(current or (0.0,) * 10) + [0.0] * 10
    (gx0, gy0, k0, s10, _a10, s20, _a20, wa0, wb0,
     sha0) = params0[:10]
    if not radial:
        k0 = 0.0
    if not local_w:
        s10 = 0.0
    if not local_w2:
        s20 = 0.0
    if not wrinkle:
        wa0 = wb0 = 0.0
    if not shadow:
        sha0 = 0.0
    rows, ys = [], []
    for c in range(3):
        for i, (x, y) in enumerate(positions):
            w1 = local_w[i] if local_w else 0.0
            w2 = local_w2[i] if local_w2 else 0.0
            spatial0 = 1.0 + gx0 * x + gy0 * y - k0 * (x * x + y * y)
            lf1 = 1.0 - s10 * w1
            lf2 = 1.0 - s20 * w2
            sin_b = wrinkle[0][i] if wrinkle else 0.0
            cos_b = wrinkle[1][i] if wrinkle else 0.0
            wf = 1.0 + wa0 * sin_b + wb0 * cos_b
            sh_b = shadow[i] if shadow else 0.0
            shf = 1.0 + sha0 * sh_b
            # Linearização geral: constante = F₀ − Σ p₀·∂F/∂p₀,
            # com F = espacial·L₁·L₂·W (reduz à forma anterior
            # quando W = 1).
            constant = (
                spatial0 * lf1 * lf2 * wf * shf
                - (gx0 * x + gy0 * y
                   - k0 * (x * x + y * y)) * lf1 * lf2 * wf * shf
                + s10 * w1 * spatial0 * lf2 * wf * shf
                + s20 * w2 * spatial0 * lf1 * wf * shf
                - spatial0 * lf1 * lf2 * shf
                * (wa0 * sin_b + wb0 * cos_b)
                - spatial0 * lf1 * lf2 * wf * sha0 * sh_b)
            row = [x * lf1 * lf2 * wf * shf * composite[c][i],
                   y * lf1 * lf2 * wf * shf * composite[c][i]]
            if radial:
                row.append(-(x * x + y * y) * lf1 * lf2 * wf * shf
                           * composite[c][i])
            if local_w:
                row.append(-w1 * spatial0 * lf2 * wf * shf
                           * composite[c][i])
                row.append(w1)
            if local_w2:
                row.append(-w2 * spatial0 * lf1 * wf * shf
                           * composite[c][i])
                row.append(w2)
            if wrinkle:
                row.append(spatial0 * lf1 * lf2 * shf * sin_b
                           * composite[c][i])
                row.append(spatial0 * lf1 * lf2 * shf * cos_b
                           * composite[c][i])
            if shadow:
                row.append(spatial0 * lf1 * lf2 * wf * sh_b
                           * composite[c][i])
            rows.append(row)
            ys.append(observed[i][c] - offsets[c]
                      - constant * composite[c][i])
    solved = ucr._least_squares(rows, ys)
    index = 2
    k = solved[index] if radial else 0.0
    index += 1 if radial else 0
    params = [solved[0], solved[1], k]
    for present in (local_w, local_w2, wrinkle):
        if present:
            params += [solved[index], solved[index + 1]]
            index += 2
        else:
            params += [0.0, 0.0]
    params += [solved[index] if shadow else 0.0]
    return _clamp_params(params)


def _score(rmse, gains, offsets, base, gx, gy, k=0.0,
           local_s=0.0, local_amp=0.0, local_center=None,
           local_sigma=None, local_s2=0.0, local_amp2=0.0,
           local_center2=None, local_sigma2=None,
           wrinkle=None, wrinkle_a=0.0, wrinkle_b=0.0,
           shadow=None, shadow_a=0.0):
    corners = [(x, y) for x in (-0.5, 0.5) for y in (-0.5, 0.5)]
    probe = corners + [(0.0, 0.0)]
    if local_center is not None:
        probe = probe + [tuple(local_center)]
    if local_center2 is not None:
        probe = probe + [tuple(local_center2)]
    probe_w = (_local_weights(probe, local_center, local_sigma)
               if local_center is not None else None)
    probe_w2 = (_local_weights(probe, local_center2, local_sigma2)
                if local_center2 is not None else None)
    probe_wrinkle = (_wrinkle_basis(probe, wrinkle[0], wrinkle[1])
                     if wrinkle else None)
    probe_shadow = (_shadow_basis(probe, shadow[0], shadow[1],
                                  shadow[2]) if shadow else None)
    factors = _factors(probe, gx, gy, k, probe_w, local_s,
                       probe_w2, local_s2, probe_wrinkle,
                       wrinkle_a, wrinkle_b, probe_shadow,
                       shadow_a)
    valid = (ucr._fit_valid(gains, offsets, base)
             and min(factors) > MIN_CORNER_FACTOR
             and max(factors) <= MAX_CORNER_FACTOR)
    fit = {
        "gains": [round(g, 4) for g in gains],
        "offsets": [round(o, 2) for o in offsets],
        "fitted_base": ([round(b, 1) for b in base]
                        if base is not None else None),
        "gradient": [round(gx, 4), round(gy, 4)],
        "radial_k": round(k, 4),
        "local_shadow": round(local_s, 4),
        "local_amp": round(local_amp, 2),
        "local_center": (list(local_center)
                         if local_center is not None else None),
        "local_sigma": local_sigma,
        "local2_shadow": round(local_s2, 4),
        "local2_amp": round(local_amp2, 2),
        "local2_center": (list(local_center2)
                          if local_center2 is not None else None),
        "local2_sigma": local_sigma2,
        "wrinkle": (list(wrinkle) if wrinkle else None),
        "wrinkle_a": round(wrinkle_a, 4),
        "wrinkle_b": round(wrinkle_b, 4),
        "wrinkle_amplitude": round(
            (wrinkle_a ** 2 + wrinkle_b ** 2) ** 0.5, 4),
        "shadow_edge": (list(shadow) if shadow else None),
        "shadow_a": round(shadow_a, 4),
        "raw_rmse": round(rmse, 3),
        "fit_valid": valid,
    }
    if not valid:
        return rmse + ucr.INVALID_FIT_PENALTY, fit
    return (rmse + GRADIENT_PENALTY * (gx * gx + gy * gy)
            + RADIAL_PENALTY * k * k
            + LOCAL_PENALTY * (local_s * local_s
                               + (local_amp / 60.0) ** 2
                               + local_s2 * local_s2
                               + (local_amp2 / 60.0) ** 2)
            + WRINKLE_PENALTY * (wrinkle_a ** 2
                                 + wrinkle_b ** 2)
            + SHADOW_PENALTY * shadow_a ** 2), fit


def _fit_spatial_affine(samples, observed, alpha_hypothesis, positions,
                        radial=False, local_w=None, local_center=None,
                        local_sigma=None, local_w2=None,
                        local_center2=None, local_sigma2=None,
                        wrinkle=None, shadow=None):
    """Alfa linear: alternância ganho/offset/base × gradiente."""
    weights = [um._alpha_weights(alpha_hypothesis, alpha)
               for _chan, alpha in samples]
    base_identified = max(q for _p, q in weights) > 1e-9
    params = [0.0] * 10
    omega = (LOCAL_RELAXATION
             if (local_w or local_w2 or wrinkle or shadow) else 1.0)
    best = None
    # Borda suave é quase degenerada com o gradiente: a
    # alternância precisa de mais rodadas para separar os dois
    # (oráculo suave 90° parava em a=-0,18 contra -0,5 real).
    for _round in range(30 if shadow else 10):
        (gx, gy, k, local_s, _amp, local_s2, _amp2,
         wrinkle_a, wrinkle_b, shadow_a) = params
        factors = _factors(positions, gx, gy, k, local_w, local_s,
                           local_w2, local_s2, wrinkle,
                           wrinkle_a, wrinkle_b, shadow,
                           shadow_a)
        amp_terms = _amp_terms(local_w, local_w2, params)
        gains, offsets, base, composite = [], [], [], []
        squared = 0.0
        for c in range(3):
            rows = [[f * p * chan[c], f * q, 1.0]
                    for (chan, _a), (p, q), f
                    in zip(samples, weights, factors, strict=True)]
            ys = [obs[c] - (amp_terms[i] if amp_terms else 0.0)
                  for i, obs in enumerate(observed)]
            a_coef, b_coef, offset = ucr._least_squares(rows, ys)
            gains.append(a_coef)
            offsets.append(offset)
            base.append(b_coef / a_coef if a_coef else 0.0)
            composite.append([a_coef * p * chan[c] + b_coef * q
                              for (chan, _a), (p, q)
                              in zip(samples, weights, strict=True)])
            squared += sum(
                (a_coef * row[0] + b_coef * row[1] + offset - y) ** 2
                for row, y in zip(rows, ys, strict=True))
        rmse = math.sqrt(squared / (3 * len(observed)))
        if best is not None and rmse > best[0] + 1e-9:
            break
        best = (rmse, gains, offsets, base, list(params))
        solved = _solve_gradient(composite, offsets, observed,
                                 positions, radial, local_w,
                                 current=params, local_w2=local_w2,
                                 wrinkle=wrinkle, shadow=shadow)
        converged = all(abs(q - p) < tol for p, q, tol in zip(
            params, solved,
            (1e-4, 1e-4, 1e-4, 1e-4, 1e-3, 1e-4, 1e-3,
             1e-4, 1e-4, 1e-4),
            strict=True))
        params = _relax(params, solved, omega)
        if converged:
            break
    rmse, gains, offsets, base, params = best
    return _score(rmse, gains, offsets,
                  base if base_identified else None,
                  params[0], params[1], params[2], params[3],
                  params[4], local_center, local_sigma, params[5],
                  params[6], local_center2, local_sigma2,
                  wrinkle[2] if wrinkle else None,
                  params[7], params[8],
                  shadow[-1] if shadow else None, params[9])


def _fit_spatial_blend_linear(samples, observed, positions, init,
                              radial=False, local_w=None,
                              local_center=None, local_sigma=None,
                              local_w2=None, local_center2=None,
                              local_sigma2=None, wrinkle=None,
                              shadow=None):
    """Blend em luz linear: alternância ganho/offset/base/gradiente."""
    gains = [float(g) for g in init["gains"]]
    offsets = [float(o) for o in init["offsets"]]
    base = [min(254.0, max(1.0, float(b)))
            for b in (init["fitted_base"] or (160.0, 160.0, 160.0))]
    params = [float(v) for v in init["gradient"]] + [
        float(init.get("radial_k", 0.0)) if radial else 0.0,
        float(init.get("local_shadow", 0.0)) if local_w else 0.0,
        float(init.get("local_amp", 0.0)) if local_w else 0.0,
        float(init.get("local2_shadow", 0.0)) if local_w2 else 0.0,
        float(init.get("local2_amp", 0.0)) if local_w2 else 0.0,
        float(init.get("wrinkle_a", 0.0)) if wrinkle else 0.0,
        float(init.get("wrinkle_b", 0.0)) if wrinkle else 0.0,
        float(init.get("shadow_a", 0.0)) if shadow else 0.0]
    omega = (LOCAL_RELAXATION
             if (local_w or local_w2 or wrinkle or shadow) else 1.0)
    best = None
    decoded = [[alpha_observation._srgb_decode(chan[c])
                for c in range(3)] for chan, _a in samples]
    fractions = [alpha / 255 for _chan, alpha in samples]

    def unit(index, c, base_value):
        x = fractions[index]
        return alpha_observation._srgb_encode(
            x * decoded[index][c]
            + (1 - x) * alpha_observation._srgb_decode(base_value))

    for _outer in range(18 if shadow else 6):
        (gx, gy, k, local_s, _amp, local_s2, _amp2,
         wrinkle_a, wrinkle_b, shadow_a) = params
        factors = _factors(positions, gx, gy, k, local_w, local_s,
                           local_w2, local_s2, wrinkle,
                           wrinkle_a, wrinkle_b, shadow,
                           shadow_a)
        amp_terms = _amp_terms(local_w, local_w2, params)
        for _round in range(6):
            for c in range(3):
                rows = [[factors[i] * unit(i, c, base[c]), 1.0]
                        for i in range(len(observed))]
                gains[c], offsets[c] = ucr._least_squares(
                    rows, [obs[c] - (amp_terms[i] if amp_terms else 0.0)
                           for i, obs in enumerate(observed)])
            for c in range(3):
                def error(candidate, c=c, factors=factors,
                          amps=amp_terms):
                    return sum(
                        (factors[i] * gains[c] * unit(i, c, candidate)
                         + offsets[c]
                         + (amps[i] if amps else 0.0)
                         - observed[i][c]) ** 2
                        for i in range(len(observed)))

                for _step in range(4):
                    current = base[c]
                    f0 = error(current)
                    plus = min(255.0, current + 1.0)
                    minus = max(0.0, current - 1.0)
                    f_plus, f_minus = error(plus), error(minus)
                    gradient = (f_plus - f_minus) / max(plus - minus,
                                                        1e-9)
                    curvature = f_plus - 2 * f0 + f_minus
                    if curvature <= 1e-9:
                        break
                    move = min(32.0, max(-32.0, -gradient / curvature))
                    base[c] = min(255.0, max(0.0, current + move))
                    if abs(move) < 0.01:
                        break
        composite = [[gains[c] * unit(i, c, base[c])
                      for i in range(len(observed))]
                     for c in range(3)]
        squared = sum(
            (factors[i] * composite[c][i] + offsets[c]
             + (amp_terms[i] if amp_terms else 0.0)
             - observed[i][c]) ** 2
            for i in range(len(observed)) for c in range(3))
        rmse = math.sqrt(squared / (3 * len(observed)))
        if best is not None and rmse > best[0] + 1e-9:
            break
        best = (rmse, list(gains), list(offsets), list(base),
                list(params))
        solved = _solve_gradient(composite, offsets, observed,
                                 positions, radial, local_w,
                                 current=params, local_w2=local_w2,
                                 wrinkle=wrinkle, shadow=shadow)
        converged = all(abs(q - p) < tol for p, q, tol in zip(
            params, solved,
            (1e-4, 1e-4, 1e-4, 1e-4, 1e-3, 1e-4, 1e-3,
             1e-4, 1e-4, 1e-4),
            strict=True))
        params = _relax(params, solved, omega)
        if converged:
            break
    rmse, gains, offsets, base, params = best
    return _score(rmse, gains, offsets, base, params[0], params[1],
                  params[2], params[3], params[4], local_center,
                  local_sigma, params[5], params[6], local_center2,
                  local_sigma2, wrinkle[2] if wrinkle else None,
                  params[7], params[8],
                  shadow[-1] if shadow else None, params[9])


def classify_by_transform(observed_by_transform, radial=False,
                          exclude=(), local_center=None,
                          local_sigma=0.2, local_center2=None,
                          local_sigma2=0.2, wrinkle=None,
                          shadow=None) -> dict:
    """560 combinações com gradiente espacial compartilhado.

    Com ``radial=True`` o sombreamento ganha o termo compartilhado
    ``−k·(x²+y²)`` (vinheta/curvatura; ver
    ``backend/unified_radial_shading.py``). ``exclude`` lista índices
    de regiões (0–21, ordem de ``um.REGIONS``) fora do ajuste — usado
    patches fora do ajuste; o mesmo conjunto sai de todas as
    candidatas. Com ``local_center=(x, y)`` o sombreamento ganha o
    termo gaussiano compartilhado de luz local (sombra multiplicativa
    ``−s·w`` + brilho especular aditivo ``A·w``; ver
    ``backend/unified_local_light.py``). Com ``local_center2`` entra
    um segundo termo igual, compondo multiplicativamente — sombra de
    dobra e ponto quente do flash na mesma foto (20/12/2026).
    """
    for center, sigma in ((local_center, local_sigma),
                          (local_center2, local_sigma2)):
        _check(center is None
               or (isinstance(center, (list, tuple))
                   and len(center) == 2
                   and all(isinstance(v, (int, float))
                           and not isinstance(v, bool)
                           and -0.75 <= v <= 0.75 for v in center)
                   and isinstance(sigma, (int, float))
                   and 0.05 <= sigma <= 0.6),
               "local_center/local_sigma fora do modelo de luz local.")
    _check(wrinkle is None
           or (isinstance(wrinkle, (list, tuple))
               and len(wrinkle) == 2
               and all(isinstance(v, (int, float))
                       and not isinstance(v, bool) for v in wrinkle)
               and 0.5 <= wrinkle[0] <= 12
               and 0 <= wrinkle[1] < 180),
           "wrinkle deve ser (frequência, ângulo°) no modelo.")
    _check(shadow is None
           or (isinstance(shadow, (list, tuple))
               and len(shadow) == 3
               and all(isinstance(v, (int, float))
                       and not isinstance(v, bool) for v in shadow)
               and 0 <= shadow[0] < 360
               and -0.75 <= shadow[1] <= 0.75
               and 0.005 <= shadow[2] <= 0.5),
           "shadow deve ser (ângulo°, offset, suavidade) no modelo.")
    _check(isinstance(observed_by_transform, dict)
           and set(observed_by_transform)
           == set(uv_orientation.TRANSFORMS),
           "Observação deve trazer as 8 transformações candidatas.")
    excluded = frozenset(exclude)
    _check(all(isinstance(i, int) and not isinstance(i, bool)
               and 0 <= i < len(um.REGIONS) for i in excluded),
           "exclude deve trazer índices de região válidos.")
    keep = [i for i in range(len(um.REGIONS)) if i not in excluded]
    _check(len(keep) >= 12, "exclude remove patches demais.")
    flats = {t: [um._validate_observed(observed_by_transform[t])[i]
                 for i in keep]
             for t in uv_orientation.TRANSFORMS}
    sources = [um.REGIONS[i][3] for i in keep]
    scores = []
    for transform in uv_orientation.TRANSFORMS:
        flat = flats[transform]
        positions = [_positions(transform)[i] for i in keep]
        local_w = (_local_weights(positions, local_center, local_sigma)
                   if local_center is not None else None)
        local_w2 = (_local_weights(positions, local_center2,
                                   local_sigma2)
                    if local_center2 is not None else None)
        wrinkle_basis = None
        if wrinkle is not None:
            sins, coss = _wrinkle_basis(positions, wrinkle[0],
                                        wrinkle[1])
            wrinkle_basis = (sins, coss, tuple(wrinkle))
        shadow_basis = None
        if shadow is not None:
            shadow_basis = _shadow_basis(
                positions, shadow[0], shadow[1], shadow[2])
            shadow_basis = shadow_basis + [tuple(shadow)]
        for channel_hypothesis in channel_observation.HYPOTHESES:
            samples = [(um.apply_channel(channel_hypothesis, rgba[:3]),
                        rgba[3]) for rgba in sources]
            srgb_fit = None
            for alpha_hypothesis in alpha_observation.HYPOTHESES:
                if alpha_hypothesis == "alpha_blend_linear":
                    rmse, fit = _fit_spatial_blend_linear(
                        samples, flat, positions, srgb_fit, radial,
                        local_w, local_center, local_sigma, local_w2,
                        local_center2, local_sigma2, wrinkle_basis,
                        shadow_basis)
                else:
                    rmse, fit = _fit_spatial_affine(
                        samples, flat, alpha_hypothesis, positions,
                        radial, local_w, local_center, local_sigma,
                        local_w2, local_center2, local_sigma2,
                        wrinkle_basis, shadow_basis)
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
    candidates = [s for s in scores
                  if s["rmse"] - best["rmse"] < MIN_MARGIN]
    dynamic_range = (max(c for flat in flats.values() for rgb in flat
                         for c in rgb)
                     - min(c for flat in flats.values() for rgb in flat
                           for c in rgb))
    best_values = [c for rgb in flats[best["transform"]] for c in rgb]
    saturated_fraction = (sum(1 for c in best_values
                              if c >= SATURATION_LEVEL)
                          / len(best_values))
    saturation_gate = saturated_fraction > MAX_SATURATED_FRACTION
    if best["rmse"] > MAX_RMSE or dynamic_range < MIN_DYNAMIC_RANGE:
        verdict = "incompatible"
    elif margin < MIN_MARGIN or saturation_gate:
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
                         and not saturation_gate
                         and dimension_margin >= MIN_MARGIN),
            "nearest_rival": rival[dimension],
        }
    family_name = next(
        (name for name, family in CHANNEL_FAMILIES.items()
         if best["channel"] in family), None)
    family_only = (
        verdict == "ambiguous" and not saturation_gate
        and family_name is not None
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
                        for k in ("transform", "channel", "alpha",
                                  "rmse")}
                       for s in candidates]
        if verdict == "ambiguous" else [],
        "margin": margin,
        "dimensions": dimensions,
        "channel_family_ambiguity": family_only,
        "channel_family": family_name if family_only else None,
        "dynamic_range": round(dynamic_range, 3),
        "saturated_fraction": round(saturated_fraction, 3),
        "saturation_gate": saturation_gate,
        "fit": best["fit"],
        "combinations_scored": len(scores),
        "excluded_regions": sorted(excluded),
        "method": ("spatial_gradient_radial_dual_local_affine"
                   if radial and local_center2 is not None else
                   "spatial_gradient_radial_local_per_channel_affine"
                   if radial and local_center is not None else
                   "spatial_gradient_radial_per_channel_affine"
                   if radial else
                   "spatial_gradient_per_channel_affine"),
        "evidence": "D",
        "native_ready": False,
        "note": ("Hipóteses seguem E: classificar não eleva evidência "
                 "sem a fonte registrada da observação. Pipeline "
                 "assumido: canal → alfa sobre a base → gradiente "
                 "espacial compartilhado → ganho/offset por canal; "
                 "saturação acima de 10% rebaixa o veredito."),
    }


def classify_photo(image, quad, radial=False) -> dict:
    """Amostragem em perspectiva (8 candidatas) + gradiente espacial."""
    observed = {t: um.sample_unified(image, quad, t)
                for t in uv_orientation.TRANSFORMS}
    verdict = classify_by_transform(observed, radial=radial)
    verdict["method"] = ("perspective_spatial_gradient_radial"
                         if radial else "perspective_spatial_gradient")
    return verdict


def evaluate_photo(image, quad, provenance, radial=False) -> dict:
    """Sessão de uma foto só, robusta a gradiente, c/ proveniência."""
    problems = observation_session.validate_provenance(provenance)
    verdict = classify_photo(image, quad, radial=radial)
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


def degrade_spatial(observed_by_transform, gx=0.0, gy=0.0,
                    gains=(1.0, 1.0, 1.0), offsets=(0.0, 0.0, 0.0),
                    noise=0.0, seed=1):
    """Degradação sintética: gradiente espacial + ganho/offset/ruído.

    O fator espacial usa as coordenadas físicas de cada ponto
    amostrado (centros colocados pela candidata), com recorte
    0–255 — saturação incluída, como numa captura real.
    """
    rng = random.Random(seed)
    result = {}
    for transform, observed in observed_by_transform.items():
        positions = _positions(transform)
        factors = _factors(positions, gx, gy)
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


HARNESS_SCENARIOS = {
    "limpo": {},
    "gradiente_0.4": {"gx": 0.4, "gy": 0.2},
    "gradiente_0.8": {"gx": 0.8, "gy": 0.4},
    "gradiente_0.8_balanco_ruido": {
        "gx": 0.8, "gy": -0.5, "gains": (1.15, 1.0, 0.82),
        "offsets": (8.0, -4.0, 10.0), "noise": 3.0, "seed": 3},
    "gradiente_1.2_saturado": {"gx": 1.2, "gy": 0.6},
}


def _judge(case, verdict) -> dict:
    """ok / family-ok / unresolved / WRONG por dimensão."""
    truth = dict(zip(("transform", "channel", "alpha"), case,
                     strict=True))
    out = {}
    for name, expected in truth.items():
        dimension = verdict["dimensions"][name]
        if not dimension["resolved"]:
            out[name] = "unresolved"
        elif dimension["value"] == expected:
            out[name] = "ok"
        else:
            out[name] = "WRONG"
    if verdict["channel_family_ambiguity"]:
        # O veredito escalar (unified_marker) não traz channel_family;
        # deriva da família que contém o melhor canal.
        family_name = verdict.get("channel_family") or next(
            name for name, members in CHANNEL_FAMILIES.items()
            if verdict["best"]["channel"] in members)
        family = CHANNEL_FAMILIES[family_name]
        out["channel"] = ("family-ok" if truth["channel"] in family
                          else "WRONG")
    return out


def _counts(judged_rows):
    counts = {}
    for dimension in ("transform", "channel", "alpha"):
        counts[dimension] = {}
        for row in judged_rows:
            outcome = row[dimension]
            counts[dimension][outcome] = (
                counts[dimension].get(outcome, 0) + 1)
    return counts


def spatial_report() -> dict:
    """Arnês: espacial × global (ganho/offset), mesmos casos/cenários."""
    scenarios = {}
    for name, kwargs in HARNESS_SCENARIOS.items():
        spatial_rows, global_rows = [], []
        gradient_errors, saturated = [], []
        for truth in ucr.HARNESS_CASES:
            observed = degrade_spatial(
                um.simulate_by_transform(*truth), **kwargs)
            verdict = classify_by_transform(observed)
            spatial_rows.append(_judge(truth, verdict))
            gx, gy = verdict["fit"]["gradient"]
            gradient_errors.append(max(
                abs(gx - kwargs.get("gx", 0.0)),
                abs(gy - kwargs.get("gy", 0.0))))
            saturated.append(verdict["saturated_fraction"])
            global_rows.append(_judge(
                truth, ucr.classify_by_transform(observed)))
        scenarios[name] = {
            "spatial": _counts(spatial_rows),
            "global": _counts(global_rows),
            "gradient_error_max": round(max(gradient_errors), 3),
            "saturated_fraction_max": max(saturated),
        }
    return {
        "target": um.TARGET,
        "cases": len(ucr.HARNESS_CASES),
        "scenarios": scenarios,
        "evidence": "D",
        "native_ready": False,
    }


def _format_counts(counts):
    cells = []
    for dimension in ("transform", "channel", "alpha"):
        cells.append(", ".join(
            f"{outcome} {counts[dimension][outcome]}"
            for outcome in ("ok", "family-ok", "unresolved", "WRONG")
            if outcome in counts[dimension]))
    return cells


def to_markdown(report=None) -> str:
    report = report or spatial_report()
    lines = [
        "# Marcador unificado: sombreamento espacial (gradiente)",
        "",
        ("Evidência D (ferramenta local, arte sintética). O "
         "classificador global de ganho/offset por canal pressupõe "
         "captura fotometricamente uniforme; sobre um torso curvo o "
         "fator de luz varia ao longo da estampa. "
         "`backend/unified_spatial_shading.py` ajusta um gradiente "
         "espacial compartilhado (gx, gy) entre os canais nas 560 "
         "combinações, por alternância de mínimos quadrados, com "
         "penalidade por gradiente assumido e portões de "
         "plausibilidade. Gradiente por canal livre foi rejeitado "
         "(imita hipóteses de canal e colapsa margens). Saturação "
         "acima de 10% dos valores amostrados rebaixa o veredito "
         "para ambíguo sem dimensão resolvida — mascarar saturados "
         "foi medido e piora. Hipóteses seguem E; "
         "`native_ready=false`; alvo PPSA38500, 01.002.002, "
         "FW 13.60, entrada 1019, controle 674 intacto."),
        "",
        (f"Arnês sintético: {report['cases']} combinações "
         "representativas por cenário; contagens por dimensão "
         "(`ok` resolvido correto, `family-ok` ambíguo só na "
         "família, `unresolved` recusa honesta, `WRONG` resolvido "
         "errado)."),
        "",
        ("| Cenário | Espacial T/C/A | Global T/C/A | Erro máx. do "
         "gradiente | Saturação máx. |"),
        "|---|---|---|---|---|",
    ]
    for name, data in report["scenarios"].items():
        spatial = " / ".join(_format_counts(data["spatial"]))
        global_ = " / ".join(_format_counts(data["global"]))
        lines.append(
            f"| {name} | {spatial} | {global_} | "
            f"{data['gradient_error_max']:.2f} | "
            f"{data['saturated_fraction_max']:.1%} |")
    lines += [
        "",
        ("Leitura: gradiente moderado já degradava a leitura "
         "global (alfa sem resolução em 3 de 7) e o forte a "
         "recusava; o ajuste espacial resolve transformação e "
         "alfa em 7 de 7 até o gradiente forte, e parcialmente "
         "com balanço de branco e ruído somados — sem nenhum "
         "WRONG em cenário algum. No cenário saturado o portão "
         "recusa em vez de resolver errado: a captura futura deve "
         "evitar recorte nos patches claros. Nenhuma dimensão é "
         "elevada sem a fonte registrada da observação."),
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--markdown", action="store_true",
                        help="imprime o documento do arnês espacial")
    args = parser.parse_args()
    report = spatial_report()
    if args.markdown:
        print(to_markdown(report))
    else:
        print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
