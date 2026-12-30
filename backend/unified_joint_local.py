"""Captura conjunta do marcador unificado: gamma + luz local.

Os eixos anteriores tratam gamma (``unified_joint_capture``: gamma ×
gradiente/radial) e luz localizada (``unified_local_light``: brilho
especular/sombra gaussiana sobre radial, gamma 1) em separado, mas
uma foto real tem os dois: tone mapping da câmera sobre o ponto
quente do flash ou a sombra de uma dobra. Medido neste ciclo
(arnês sintético, 7 casos representativos): gamma 0,65 + brilho
de amplitude 80 fora do centro deixa o alfa sem resolução em 4 de
7 casos no classificador conjunto radial (alfa ``ok`` só 3/7, sem
WRONG) — o blob não modelado infla o resíduo e apaga a margem
entre hipóteses de alfa.

Ajustar gamma × grade de centros em produto custaria centenas de
classificações de 560 combinações. Em vez disso, alternância em
três estágios, cada um reusando um classificador já validado:

1. conjunto radial estima gamma (grade logarítmica × espacial);
2. com a observação corrigida por esse gamma, o resgate de luz
   local procura centro/σ do blob (grade 3×3 com refino);
3. gamma é reestimado na grade com o termo local **fixo** no
   centro/σ encontrados — o mínimo do score conjunto
   (RMSE + penalidade por ``|ln gamma|``) é a leitura final.

O resgate só é tentado se o RMSE do estágio 1 passar de 5 (foto
ilegível) e só é aceito se o RMSE final cair a no máximo 60% do
inicial com termo local significativo; caso contrário vale o
veredito do estágio 1, com a tentativa registrada. O portão de
saturação é medido na observação original, como no conjunto.

Ciclo 19/12/2026 (10:53): o caso gamma 0,5 + sombra local 0,7
seguia sem resgate. Medido: a ordem da alternância não era o
problema — o centro do blob é encontrado já no gamma enviesado
do estágio 1 (0,654; centro estimado (-0,3, 0,15) × verdadeiro
(-0,25, 0,2)), mas o portão intermediário do resgate local
(RMSE ≤60% **antes** de reestimar gamma) descartava o candidato
(7,46/11,10 = 67%) e o estágio 3 nunca rodava. Retendo o
candidato significativo que melhora o RMSE, a grade de gamma
recupera 0,484 e o RMSE cai a 6,69 — 60,3% do inicial, ainda
acima do portão final, porque centro/σ da grade grosseira
(0,15/0,2 de resolução) não casam com o blob. Por isso, quando
a aceitação final falha, centro/σ são refinados por descida de
coordenadas (±0,05 no centro, ±0,025/±0,05 em σ, no gamma
estimado) e gamma é reestimado uma vez: centro (-0,25, 0,2),
σ 0,175, gamma 0,509, RMSE 3,66 (33% do inicial). O alfa volta
ao valor correto, mas com margem 2,41 abaixo do portão — recusa
honesta, sem WRONG. Os portões finais não mudaram.

Ciclo 20/12/2026 (00:53): com o layout azure invertido, o mesmo
caso passou no portão final já na grade grosseira (RMSE 56,6% do
inicial, centro (-0,3, 0,3), gamma 0,84) e o refino — que só
rodava quando a aceitação falhava — nunca acontecia: resgate
aceito com gamma errado e alfa sem resolução. O refino centro/σ
passa a rodar em toda passagem (até 3, para quando o centro
estabiliza), sempre seguido de nova grade de gamma; é monótono
no score e os portões finais não mudaram.

Ciclo 20/12/2026 (02:53): o caso rot90 do mesmo cenário seguia
sem resgate — centro do estágio 2 em (0, -0,3), mínimo local do
polimento, com o centro verdadeiro em (-0,25, 0,2). Se o caminho
normal não passa no portão final, os quatro centros de quadrante
(±0,3, ±0,3) são triados na grade de gamma e o melhor é polido
(multi-start); portões finais inalterados.

Ciclo 20/12/2026 (04:53): o multi-start também roda quando o
candidato do estágio 2 nem é retido — centro/termo estimados no
gamma enviesado do estágio 1 podem falhar no portão de retenção
mesmo havendo blob real, e antes o veredito do estágio 1 era
devolvido sem triagem alguma. O gatilho fica registrado em
``joint_local.multi_start.trigger`` (``candidate_not_retained``
× ``final_gate_failed``); portões finais inalterados.

Ciclo 20/12/2026 (06:53): a triagem do multi-start passa a
incluir, nos dois gatilhos, sementes de canto e de borda
(±0,45) com σ estreito (0,15), além dos quadrantes. Medido com
blob estreito na borda (centro (0,45, 0), σ 0,15, sombra 0,7,
gamma 0,5): a semente de quadrante mais próxima pontua 12,32 e
a de canto 13,46 na grade de gamma, contra 2,31 da semente de
borda verdadeira — sem ela, um mínimo local do caminho normal
ou uma recusa de retenção com blob de borda não teriam semente
capaz de enxergar o blob. O custo extra é só no caminho de
falha; portões finais inalterados.

Ciclo 20/12/2026 (08:53): blob difuso de canto (centro
(0,45, 0,45), σ 0,28, sombra 0,7, gamma 0,5) era resgatado
pela semente do canto **errado** (0,45, -0,45; score 8,22) e
aceito com canal/alfa sem resolução — a semente estreita do
canto verdadeiro pontua 11,63, pior que quadrantes, porque a
grade de gamma só enxerga o blob com σ próximo do verdadeiro
(semente larga σ 0,28 no canto verdadeiro: score 2,36, gamma
0,497). Cantos e bordas ganham também sementes largas
(σ 0,28) nos dois gatilhos. Blob difuso de borda (0,45, 0),
σ 0,28 já era resgatado pelo caminho normal (T ok, canal
family-ok, alfa ok); as sementes largas cobrem a falha dele.
Portões finais inalterados.

Ciclo 20/12/2026 (12:53): a triagem do multi-start vira duas
fases — grade grosseira de gamma (passo 0,3 em ln gamma, 5
pontos) nas 23 sementes e grade completa só nas finalistas
(4 melhores + margem 4,0). Medido no blob difuso central:
semente verdadeira 6,38 na grade grosseira contra ~13,0 da
melhor errada; deslocar 0,15 em ln gamma do ótimo infla o
score da verdadeira em <1. Triagem típica cai de ~391 para
~183 classificações; escolha, polimento e portões seguem
sobre o score completo, com a fase de cada semente registrada.

Ciclo 20/12/2026 (14:53): degradação combinada realista
(gradiente 0,4/−0,3 + radial 0,5 + sombra 0,7 + balanço de
branco + gamma 0,65 + ruído 2) era resgatada com gamma 0,705
e alfa sem resolução (margem 5,19) — o fator local compunha
aditivamente com o espacial (espacial − s·w), mas a sombra
escurece a luz que já varia: o fator passa a ser
espacial × (1 − s·w), com a regressão espacial linearizada em
torno dos parâmetros atuais (``unified_spatial_shading``).
Oráculo combinado sem ruído: RMSE bruto 2,63 → 0,66, margem de
alfa 5,80 → 7,16; classificação completa com ruído: gamma
0,654, alfa ok (margem 6,17), zero WRONG.

Ciclo 20/12/2026 (16:53): sombra e brilho simultâneos em cantos
opostos (sombra 0,7 em (−0,3, 0,3) + brilho 80 em (0,3, −0,3),
σ 0,2, gamma 0,65) não têm modelo de um termo — oráculo de um
termo em qualquer dos centros verdadeiros fica em RMSE 16–18 e
o alfa sem resolução. O ajuste espacial ganha um segundo termo
local (``local_center2`` em ``unified_spatial_shading``, fatores
compondo multiplicativamente, penalidade por termo); se o
resgate de um termo (incl. multi-start) não passa no portão
final, o segundo centro é triado (quadrantes/cantos/bordas/
centro, σ 0,2, grade grosseira de gamma, finalistas na
completa) com o primeiro centro fixo no melhor de um termo, e
polido (refino do segundo centro/σ + grade de gamma). Aceitação
inalterada (≤60% + termo significativo), exigindo também o
segundo termo significativo. Oráculo duplo nos centros
verdadeiros: RMSE penalizado 4,07 (bruto ~0,6), alfa resolvido
com margem 9,1, zero WRONG.

Custo: ~54 classificações espaciais por foto resgatada, mais
~37 por passagem de refino (minutos em Python puro); o
multi-start só na falha soma a triagem em duas fases das até
23 sementes (~183 classificações típicas) mais um polimento —
aceitável para
uma sessão de observação única, não para tempo real. O arnês
do relatório usa subconjunto de casos pelo mesmo motivo.

Evidência da ferramenta: D (local, sintética). Hipóteses seguem E;
``native_ready=false``. Alvo: PPSA38500, 01.002.002, FW 13.60,
entrada 1019, controle 674 intacto, arte sintética.
"""

from __future__ import annotations

import argparse
import json
import math

from . import observation_session, uv_orientation
from . import unified_capture_robustness as ucr
from . import unified_gamma as ug
from . import unified_joint_capture as ujc
from . import unified_local_light as ull
from . import unified_marker as um
from . import unified_spatial_shading as uss

RESCUE_MIN_RMSE = ull.RESCUE_MIN_RMSE
RESCUE_MAX_RATIO = ull.RESCUE_MAX_RATIO
# Candidato do estágio 2 retido mesmo sem passar no portão
# intermediário, se o termo é significativo e já melhora o RMSE
# nesse nível; a aceitação continua sendo só a final (60%).
CANDIDATE_MAX_RATIO = 0.85
REFINE_CENTER_STEP = 0.05
REFINE_SIGMA_STEPS = (-0.05, -0.025, 0.025, 0.05)
REFINE_SIGMA_BOUNDS = (0.1, 0.35)
REFINE_CENTER_BOUND = 0.6
# Multi-start (20/12/2026, ciclo 02:53): se o resgate a partir do
# centro do estágio 2 não passa no portão final, os quatro centros
# de quadrante são triados na grade de gamma e o melhor é polido.
# Só roda na falha — foto resgatada no caminho normal não paga.
MULTI_START_SEEDS = ((-0.3, 0.3), (0.3, 0.3), (-0.3, -0.3),
                     (0.3, -0.3))
MULTI_START_SIGMA = 0.2
# Sementes de canto (20/12/2026, ciclo 04:53): blob estreito no
# canto (centro (0,45, 0,45), σ 0,15, sombra 0,7, gamma 0,5) nem
# retém candidato no estágio 2 e as sementes de quadrante
# (±0,3, σ 0,2) pontuam ~14,2–14,6 — indistinguíveis entre si e
# do estágio 1 — porque a grade de gamma só enxerga o blob com
# centro **e** σ próximos dos verdadeiros (oráculo no centro/σ
# verdadeiros: score 2,31, gamma 0,497).
# Sementes de borda (20/12/2026, ciclo 06:53): o mesmo vale para
# blob estreito no meio da borda (centro (0,45, 0), σ 0,15):
# quadrante pontua 12,32, canto 13,46, borda verdadeira 2,31.
# Cantos e bordas com σ estreito entram na triagem nos dois
# gatilhos — custo só no caminho de falha.
CORNER_SEEDS = ((-0.45, 0.45), (0.45, 0.45), (-0.45, -0.45),
                (0.45, -0.45))
EDGE_SEEDS = ((-0.45, 0.0), (0.45, 0.0), (0.0, 0.45),
              (0.0, -0.45))
PERIPHERY_SIGMA = 0.15
# Sementes largas de periferia (20/12/2026, ciclo 08:53): blob
# difuso de canto (centro (0,45, 0,45), σ 0,28, sombra 0,7,
# gamma 0,5) — a semente estreita do canto verdadeiro pontua
# 11,63 na grade de gamma, pior que a do canto errado (8,22),
# que era escolhida e aceita com canal/alfa sem resolução; a
# semente larga no canto verdadeiro pontua 2,36 (gamma 0,497).
# Cantos e bordas com σ largo entram na triagem nos dois
# gatilhos, ao lado das estreitas — custo só no caminho de falha.
PERIPHERY_WIDE_SIGMA = 0.28
# Sementes centrais (20/12/2026, ciclo 10:53): a triagem cobria
# quadrantes e periferia, mas nenhum centro — blob difuso central
# (centro (0, 0), σ 0,28, sombra 0,7, gamma 0,5; estágio 1 estima
# gamma 1,0, RMSE 13,04) pontua ~13,1-13,4 em todas as sementes
# existentes, indistinguível do estágio 1, contra 6,31 da semente
# central σ 0,2 (gamma 0,522) e 8,22 da σ 0,28. O centro entra
# com σ estreito/médio/largo nos dois gatilhos — custo só na
# falha. (Quadrante difuso (0,3, 0,3) σ 0,28 já era enxergado
# pela semente de quadrante σ 0,2: 6,05 contra 7,14 da larga,
# então semente larga de quadrante não foi adicionada.)
CENTER_SEED = (0.0, 0.0)
CENTER_SIGMAS = (PERIPHERY_SIGMA, MULTI_START_SIGMA,
                 PERIPHERY_WIDE_SIGMA)
# Triagem em duas fases (20/12/2026, ciclo 12:53): com 23
# sementes, a grade completa de gamma (13 pontos + refino) em
# todas custava ~391 classificações (~10 min) só na triagem.
# Medido no blob difuso central: numa grade grosseira de passo
# 0,3 em ln gamma a semente verdadeira pontua 6,38 contra
# ~13,0 da melhor semente errada — a curva score × ln gamma é
# suave o bastante (deslocar 0,15 do ótimo infla o score da
# semente verdadeira em <1) para a fase grosseira separar.
# Todas as sementes são pontuadas na grade grosseira (subconjunto
# da completa, logo score grosseiro ≥ score completo da mesma
# semente); só as finalistas — as 4 melhores e qualquer uma a
# até 4,0 do melhor score grosseiro — ganham a grade completa,
# e a escolha/polimento/portões seguem idênticos sobre o score
# completo. Custo típico: 23×5 + 4×17 = 183 classificações.
SCREEN_LOG_GAMMA_GRID = ug.LOG_GAMMA_GRID[::3]
SCREEN_FINALISTS = 4
SCREEN_MARGIN = 4.0


class UnifiedJointLocalError(ValueError):
    """Observação inválida para o classificador conjunto+local."""


def _check(condition, message):
    if not condition:
        raise UnifiedJointLocalError(message)


def degrade_joint_local(observed_by_transform, gamma=1.0,
                        second_local=None, **local_kwargs):
    """Degradação sintética: luz local na peça, gamma da câmera depois.

    ``second_local`` (dict de kwargs de ``degrade_local``) aplica um
    segundo blob — sombra de dobra e ponto quente simultâneos.
    """
    _check(gamma > 0, f"Gamma deve ser positivo: {gamma}")
    lit = ull.degrade_local(observed_by_transform, **local_kwargs)
    if second_local:
        lit = ull.degrade_local(lit, **second_local)
    return ug.apply_gamma(lit, gamma)


def _score_at_local(observed_by_transform, log_gamma, center, sigma,
                    center2=None, sigma2=0.2):
    gamma = math.exp(log_gamma)
    corrected = ug.apply_gamma(observed_by_transform, 1.0 / gamma)
    verdict = uss.classify_by_transform(
        corrected, radial=True, local_center=center, local_sigma=sigma,
        local_center2=center2, local_sigma2=sigma2)
    score = verdict["best"]["rmse"] + ug.GAMMA_PENALTY * abs(log_gamma)
    return {"log_gamma": log_gamma, "gamma": gamma,
            "score": round(score, 3), "verdict": verdict}


def _gamma_grid_with_local(observed_by_transform, center, sigma,
                           grid=None, refine=True, center2=None,
                           sigma2=0.2):
    evaluated = [_score_at_local(observed_by_transform, lg, center,
                                 sigma, center2, sigma2)
                 for lg in (grid or ug.LOG_GAMMA_GRID)]
    best = min(evaluated, key=lambda row: row["score"])
    for step in (ug.REFINE_STEPS if refine else ()):
        for delta in (-step, step):
            candidate = _score_at_local(
                observed_by_transform, best["log_gamma"] + delta,
                center, sigma, center2, sigma2)
            evaluated.append(candidate)
            if candidate["score"] < best["score"]:
                best = candidate
    return best, evaluated


def _refine_center_sigma(observed_by_transform, log_gamma, center,
                         sigma, base_rmse):
    """Descida de coordenadas em centro/σ no gamma estimado.

    A grade grosseira do resgate (passo 0,15) pode deixar o RMSE
    logo acima do portão final mesmo com gamma recuperado; o
    refino fino (±0,05, σ ±0,025/±0,05) só roda nesse caso.
    Devolve (centro, sigma, rmse, tentativas); sem melhora,
    devolve a entrada.
    """
    best_center, best_sigma, best_rmse = tuple(center), sigma, base_rmse
    tried = 0
    for _round in range(2):
        candidates = []
        for dx in (-REFINE_CENTER_STEP, 0.0, REFINE_CENTER_STEP):
            for dy in (-REFINE_CENTER_STEP, 0.0, REFINE_CENTER_STEP):
                if dx or dy:
                    candidates.append((
                        (round(max(-REFINE_CENTER_BOUND,
                                   min(REFINE_CENTER_BOUND,
                                       best_center[0] + dx)), 3),
                         round(max(-REFINE_CENTER_BOUND,
                                   min(REFINE_CENTER_BOUND,
                                       best_center[1] + dy)), 3)),
                        best_sigma))
        for delta in REFINE_SIGMA_STEPS:
            candidates.append((best_center, round(max(
                REFINE_SIGMA_BOUNDS[0],
                min(REFINE_SIGMA_BOUNDS[1], best_sigma + delta)), 3)))
        improved = False
        for cand_center, cand_sigma in candidates:
            if (cand_center, cand_sigma) == (best_center, best_sigma):
                continue
            tried += 1
            row = _score_at_local(observed_by_transform, log_gamma,
                                  cand_center, cand_sigma)
            if row["verdict"]["best"]["rmse"] < best_rmse - 0.01:
                best_center, best_sigma = cand_center, cand_sigma
                best_rmse = row["verdict"]["best"]["rmse"]
                improved = True
        if not improved:
            break
    return best_center, best_sigma, best_rmse, tried



def _polish_seed(observed_by_transform, center, sigma, best,
                 evaluated, first_rmse):
    """Refino centro/σ + nova grade de gamma até estabilizar.

    Parte de um ``best`` já triado na grade de gamma para esse
    centro (caminho normal ou triagem multi-start), refina em
    toda passagem (até 3) e devolve o retrato final com o
    veredito do portão de saturação aplicado. Monótono no score:
    o refino só move se o RMSE cai no mesmo gamma e a grade
    seguinte inclui esse gamma.
    """
    refinement = None
    for _pass in range(3):
        verdict = ujc._apply_saturation_gate(best["verdict"],
                                             observed_by_transform)
        refined_center, refined_sigma, refined_rmse, tried = (
            _refine_center_sigma(observed_by_transform,
                                 best["log_gamma"], center, sigma,
                                 verdict["best"]["rmse"]))
        refinement = {
            "tried": tried,
            "center_before": list(center),
            "sigma_before": sigma,
            "center_after": list(refined_center),
            "sigma_after": refined_sigma,
            "rmse_after": refined_rmse,
        }
        if (refined_center, refined_sigma) == (center, sigma):
            break
        center, sigma = refined_center, refined_sigma
        best, evaluated = _gamma_grid_with_local(
            observed_by_transform, center, sigma)
    verdict = ujc._apply_saturation_gate(best["verdict"],
                                         observed_by_transform)
    fit = verdict["fit"]
    significant = (abs(fit["local_shadow"]) >= ull.MIN_LOCAL_SHADOW
                   or fit["local_amp"] >= ull.MIN_LOCAL_AMP)
    accepted = (significant
                and verdict["best"]["rmse"]
                <= RESCUE_MAX_RATIO * first_rmse)
    return {"center": center, "sigma": sigma, "best": best,
            "evaluated": evaluated, "verdict": verdict,
            "fit": fit, "accepted": accepted,
            "refinement": refinement}


def _multi_start(observed_by_transform, attempt, first_rmse,
                 exclude_center=None, primary_score=None,
                 trigger="final_gate_failed"):
    """Tria os quadrantes na grade de gamma e pole o melhor.

    Usado quando o caminho normal não resgata: seja porque o
    polimento a partir do centro do estágio 2 ficou num mínimo
    local (caso rot90, 20/12/2026 02:53), seja porque o candidato
    do estágio 2 nem foi retido (centro/termo estimados no gamma
    enviesado do estágio 1 não passaram no portão de retenção) —
    nos dois casos a aceitação continua sendo só a final
    (≤60% + termo significativo); nenhum portão é afrouxado.
    Registra a triagem em ``attempt["multi_start"]`` e devolve o
    retrato polido da melhor semente, ou ``None`` sem sementes.
    """
    seeds = [(seed, MULTI_START_SIGMA)
             for seed in MULTI_START_SEEDS]
    seeds += [(seed, PERIPHERY_SIGMA)
              for seed in CORNER_SEEDS + EDGE_SEEDS]
    seeds += [(seed, PERIPHERY_WIDE_SIGMA)
              for seed in CORNER_SEEDS + EDGE_SEEDS]
    seeds += [(CENTER_SEED, sigma) for sigma in CENTER_SIGMAS]
    # Fase 1 (grosseira): todas as sementes na grade de passo
    # 0,3; fase 2 (completa): só finalistas. O score grosseiro
    # é teto do completo da mesma semente (subconjunto sem
    # refino); a margem de finalista (4,0) cobre com folga a
    # inflação medida da grade grosseira na semente verdadeira
    # (<1), mas não é prova para todo blob — por isso as 4
    # melhores entram sempre, e a fase de cada semente fica
    # registrada para auditoria.
    coarse = []
    for seed, seed_sigma in seeds:
        if (exclude_center is not None
                and abs(seed[0] - exclude_center[0]) < 0.1
                and abs(seed[1] - exclude_center[1]) < 0.1):
            continue
        seed_best, _ev = _gamma_grid_with_local(
            observed_by_transform, seed, seed_sigma,
            grid=SCREEN_LOG_GAMMA_GRID, refine=False)
        coarse.append((seed_best["score"], seed, seed_sigma,
                       seed_best))
    coarse.sort(key=lambda row: row[0])
    finalists, rest = [], []
    for rank, row in enumerate(coarse):
        if (rank < SCREEN_FINALISTS
                or row[0] <= coarse[0][0] + SCREEN_MARGIN):
            finalists.append(row)
        else:
            rest.append(row)
    screened = []
    for _coarse_score, seed, seed_sigma, _coarse_best in finalists:
        seed_best, seed_evaluated = _gamma_grid_with_local(
            observed_by_transform, seed, seed_sigma)
        screened.append((seed_best["score"], seed, seed_sigma,
                         seed_best, seed_evaluated))
    screened.sort(key=lambda row: row[0])
    attempt["multi_start"] = {
        "trigger": trigger,
        "screening": {
            "coarse_points": len(SCREEN_LOG_GAMMA_GRID),
            "seeds": len(coarse),
            "finalists": len(finalists),
            "classifications": (
                len(coarse) * len(SCREEN_LOG_GAMMA_GRID)
                + len(finalists)
                * (len(ug.LOG_GAMMA_GRID) + 2 * len(ug.REFINE_STEPS))),
        },
        "seeds_screened": [
            {"center": list(seed), "sigma": seed_sigma,
             "score": score, "phase": "full",
             "gamma": round(seed_best["gamma"], 4),
             "rmse": seed_best["verdict"]["best"]["rmse"]}
            for score, seed, seed_sigma, seed_best, _ev
            in screened] + [
            {"center": list(seed), "sigma": seed_sigma,
             "score": score, "phase": "coarse",
             "gamma": round(seed_best["gamma"], 4),
             "rmse": seed_best["verdict"]["best"]["rmse"]}
            for score, seed, seed_sigma, seed_best in rest],
        "primary_score": primary_score,
    }
    if not screened:
        return None
    _score, seed, seed_sigma, seed_best, seed_evaluated = screened[0]
    seed_run = _polish_seed(
        observed_by_transform, seed, seed_sigma,
        seed_best, seed_evaluated, first_rmse)
    attempt["multi_start"].update({
        "chosen_seed": list(seed),
        "chosen_sigma": seed_sigma,
        "chosen_accepted": seed_run["accepted"],
        "chosen_score": seed_run["best"]["score"],
        "chosen_center": list(seed_run["center"]),
    })
    return seed_run


DUAL_SEEDS = (MULTI_START_SEEDS + CORNER_SEEDS + EDGE_SEEDS
              + (CENTER_SEED,))
DUAL_SIGMA = 0.2


def _refine_second_center_sigma(observed_by_transform, log_gamma,
                                center, sigma, center2, sigma2,
                                base_rmse):
    """Descida de coordenadas no segundo centro/σ (primeiro fixo)."""
    best_center, best_sigma, best_rmse = tuple(center2), sigma2, base_rmse
    tried = 0
    for _round in range(2):
        candidates = []
        for dx in (-REFINE_CENTER_STEP, 0.0, REFINE_CENTER_STEP):
            for dy in (-REFINE_CENTER_STEP, 0.0, REFINE_CENTER_STEP):
                if dx or dy:
                    candidates.append((
                        (round(max(-REFINE_CENTER_BOUND,
                                   min(REFINE_CENTER_BOUND,
                                       best_center[0] + dx)), 3),
                         round(max(-REFINE_CENTER_BOUND,
                                   min(REFINE_CENTER_BOUND,
                                       best_center[1] + dy)), 3)),
                        best_sigma))
        for delta in REFINE_SIGMA_STEPS:
            candidates.append((best_center, round(max(
                REFINE_SIGMA_BOUNDS[0],
                min(REFINE_SIGMA_BOUNDS[1], best_sigma + delta)), 3)))
        improved = False
        for cand_center, cand_sigma in candidates:
            if (cand_center, cand_sigma) == (best_center, best_sigma):
                continue
            tried += 1
            row = _score_at_local(observed_by_transform, log_gamma,
                                  center, sigma, cand_center,
                                  cand_sigma)
            if row["verdict"]["best"]["rmse"] < best_rmse - 0.01:
                best_center, best_sigma = cand_center, cand_sigma
                best_rmse = row["verdict"]["best"]["rmse"]
                improved = True
        if not improved:
            break
    return best_center, best_sigma, best_rmse, tried


def _dual_rescue(observed_by_transform, attempt, first_rmse,
                 center, sigma):
    """Segundo termo local quando um termo só não resgata.

    Sombra de dobra e ponto quente do flash coexistem; com um
    termo o oráculo em qualquer centro verdadeiro fica em RMSE
    16-18 (20/12/2026, ciclo 16:53). O primeiro centro fica no
    melhor de um termo e o segundo é triado em duas fases
    (grade grosseira de gamma; finalistas na completa), depois
    polido. Aceitação é a final de sempre (RMSE ≤60% do estágio
    1), exigindo o segundo termo significativo — nenhum portão
    afrouxado. Registra em ``attempt["dual_local"]``.
    """
    coarse = []
    for seed in DUAL_SEEDS:
        if (abs(seed[0] - center[0]) < 0.15
                and abs(seed[1] - center[1]) < 0.15):
            continue
        seed_best, _ev = _gamma_grid_with_local(
            observed_by_transform, center, sigma,
            grid=SCREEN_LOG_GAMMA_GRID, refine=False,
            center2=seed, sigma2=DUAL_SIGMA)
        coarse.append((seed_best["score"], seed, seed_best))
    coarse.sort(key=lambda row: row[0])
    finalists = [row for rank, row in enumerate(coarse)
                 if rank < SCREEN_FINALISTS
                 or row[0] <= coarse[0][0] + SCREEN_MARGIN]
    screened = []
    for _coarse_score, seed, _coarse_best in finalists:
        seed_best, seed_evaluated = _gamma_grid_with_local(
            observed_by_transform, center, sigma, center2=seed,
            sigma2=DUAL_SIGMA)
        screened.append((seed_best["score"], seed, seed_best,
                         seed_evaluated))
    screened.sort(key=lambda row: row[0])
    _score, center2, best, evaluated = screened[0]
    sigma2 = DUAL_SIGMA
    refinement = None
    for _pass in range(3):
        verdict = ujc._apply_saturation_gate(best["verdict"],
                                             observed_by_transform)
        refined_center, refined_sigma, refined_rmse, tried = (
            _refine_second_center_sigma(
                observed_by_transform, best["log_gamma"], center,
                sigma, center2, sigma2, verdict["best"]["rmse"]))
        refinement = {
            "tried": tried,
            "center2_before": list(center2),
            "sigma2_before": sigma2,
            "center2_after": list(refined_center),
            "sigma2_after": refined_sigma,
            "rmse_after": refined_rmse,
        }
        if (refined_center, refined_sigma) == (center2, sigma2):
            break
        center2, sigma2 = refined_center, refined_sigma
        best, evaluated = _gamma_grid_with_local(
            observed_by_transform, center, sigma, center2=center2,
            sigma2=sigma2)
    verdict = ujc._apply_saturation_gate(best["verdict"],
                                         observed_by_transform)
    fit = verdict["fit"]
    second_significant = (
        abs(fit["local2_shadow"]) >= ull.MIN_LOCAL_SHADOW
        or fit["local2_amp"] >= ull.MIN_LOCAL_AMP)
    accepted = (second_significant
                and verdict["best"]["rmse"]
                <= RESCUE_MAX_RATIO * first_rmse)
    attempt["dual_local"] = {
        "attempted": True,
        "screening": {
            "coarse_points": len(SCREEN_LOG_GAMMA_GRID),
            "seeds": len(coarse),
            "finalists": len(finalists),
        },
        "first_center": list(center),
        "estimated_center2": list(center2),
        "estimated_sigma2": sigma2,
        "local2_shadow": fit["local2_shadow"],
        "local2_amp": fit["local2_amp"],
        "rescued_rmse": verdict["best"]["rmse"],
        "accepted": accepted,
    }
    return {"center": center, "sigma": sigma, "center2": center2,
            "sigma2": sigma2, "best": best, "evaluated": evaluated,
            "verdict": verdict, "fit": fit, "accepted": accepted,
            "refinement": refinement}



def classify_by_transform_joint_local(observed_by_transform) -> dict:
    """Gamma × radial, resgate local, gamma reestimado com local fixo."""
    _check(isinstance(observed_by_transform, dict)
           and set(observed_by_transform)
           == set(uv_orientation.TRANSFORMS),
           "Observação deve trazer as 8 transformações candidatas.")
    first = ujc.classify_by_transform_joint(observed_by_transform,
                                            radial=True)
    first_rmse = first["classification"]["best"]["rmse"]
    attempt = {"attempted": False, "first_rmse": first_rmse,
               "first_gamma": first["gamma_estimate"]}
    result = {
        "target": um.TARGET,
        "slot": 4,
        "control_entry_untouched": 674,
        "gamma_estimate": first["gamma_estimate"],
        "gamma_score": first["gamma_score"],
        "gamma_margin_alpha": first["gamma_margin_alpha"],
        "classification": first["classification"],
        "joint_local": attempt,
        "method": "gamma_grid+radial_then_local_then_gamma_grid_local",
        "evidence": "D",
        "native_ready": False,
        "note": ("Hipóteses seguem E: classificar não eleva evidência "
                 "sem a fonte registrada da observação. Gamma e luz "
                 "local são ajustados por alternância (gamma → centro "
                 "do blob → gamma com termo local fixo; candidato "
                 "significativo é retido mesmo sem passar no portão "
                 "intermediário, centro/σ são refinados em toda "
                 "passagem e, se o portão final falha ou o "
                 "candidato nem é retido, quadrantes, cantos e "
                 "bordas e centro são triados em multi-start); "
                 "saturação da "
                 "observação original acima de 10% rebaixa o veredito."),
    }
    if first_rmse <= RESCUE_MIN_RMSE:
        return result
    attempt["attempted"] = True
    corrected = ug.apply_gamma(observed_by_transform,
                               1.0 / first["gamma_estimate"])
    local = ull.classify_by_transform(corrected)
    attempt["local_accepted_at_first_gamma"] = bool(
        local["local_light"].get("accepted"))
    local_attempt = local["local_light"]
    candidate_significant = (
        abs(local_attempt.get("local_shadow", 0.0))
        >= ull.MIN_LOCAL_SHADOW
        or local_attempt.get("local_amp", 0.0) >= ull.MIN_LOCAL_AMP)
    attempt["candidate_retained"] = bool(
        candidate_significant
        and local_attempt.get("rescued_rmse", first_rmse)
        <= CANDIDATE_MAX_RATIO * local_attempt.get("first_rmse",
                                                   first_rmse))
    if not (attempt["local_accepted_at_first_gamma"]
            or attempt["candidate_retained"]):
        # Candidato do estágio 2 nem retido: centro/termo foram
        # estimados no gamma enviesado do estágio 1, então a
        # recusa pode ser do gamma, não da ausência de blob.
        # Antes de devolver o estágio 1, triar os quadrantes em
        # multi-start (mesmos portões finais); sem resgate, vale
        # o veredito do estágio 1 com a tentativa registrada.
        run = _multi_start(observed_by_transform, attempt,
                           first_rmse,
                           trigger="candidate_not_retained")
        if run is None:
            attempt["accepted"] = False
            return result
    else:
        center = tuple(local["local_light"]["estimated_center"])
        sigma = local["local_light"]["estimated_sigma"]
        # Refino centro/σ em toda passagem, não só quando a
        # aceitação falha: com o layout azure invertido
        # (19/12/2026) o caso gamma 0,5 + sombra 0,7 passou no
        # portão final (56,6%) com centro da grade grosseira e
        # gamma 0,84 — aceito antes de refinar, sem nunca
        # reestimar gamma no centro fino. ``_polish_seed``
        # refina sempre; ver o docstring dele.
        best, evaluated = _gamma_grid_with_local(
            observed_by_transform, center, sigma)
        run = _polish_seed(observed_by_transform, center, sigma,
                           best, evaluated, first_rmse)
        if not run["accepted"]:
            # Multi-start de quadrantes (20/12/2026): no caso
            # rot90 com gamma 0,5 + sombra 0,7 o centro do
            # estágio 2 (0, -0,3, estimado no gamma enviesado
            # 0,80 do estágio 1) é um mínimo local — o polimento
            # não sai dele e o resgate era recusado, embora o
            # centro verdadeiro (-0,25, 0,2) dê RMSE 0,93 no
            # gamma verdadeiro.
            seed_run = _multi_start(
                observed_by_transform, attempt, first_rmse,
                exclude_center=center,
                primary_score=run["best"]["score"])
            if seed_run is not None and (
                    seed_run["accepted"]
                    or seed_run["best"]["score"]
                    < run["best"]["score"]):
                run = seed_run
    if not run["accepted"]:
        # Segundo termo local (20/12/2026, ciclo 16:53): sombra +
        # brilho simultâneos não têm modelo de um termo; triar o
        # segundo centro com o primeiro no melhor de um termo,
        # mesmos portões finais.
        dual_run = _dual_rescue(observed_by_transform, attempt,
                                first_rmse, run["center"],
                                run["sigma"])
        if (dual_run["accepted"]
                or dual_run["best"]["score"] < run["best"]["score"]):
            run = dual_run
    center, sigma = run["center"], run["sigma"]
    best, evaluated = run["best"], run["evaluated"]
    verdict, fit, accepted = (run["verdict"], run["fit"],
                              run["accepted"])
    attempt["refinement"] = run["refinement"]
    attempt.update({
        "estimated_center": list(center),
        "estimated_sigma": sigma,
        "rescued_rmse": verdict["best"]["rmse"],
        "local_shadow": fit["local_shadow"],
        "local_amp": fit["local_amp"],
        "accepted": accepted,
    })
    if run.get("center2") is not None:
        attempt.update({
            "estimated_center2": list(run["center2"]),
            "estimated_sigma2": run["sigma2"],
            "local2_shadow": fit["local2_shadow"],
            "local2_amp": fit["local2_amp"],
        })
    if not accepted:
        return result
    alpha_value = verdict["dimensions"]["alpha"]["value"]
    rivals = [row for row in evaluated
              if row["verdict"]["dimensions"]["alpha"]["resolved"]
              and row["verdict"]["dimensions"]["alpha"]["value"]
              != alpha_value]
    result.update({
        "gamma_estimate": round(best["gamma"], 4),
        "gamma_score": best["score"],
        "gamma_margin_alpha": (
            round(min(row["score"] for row in rivals) - best["score"], 3)
            if rivals else None),
        "classification": verdict,
    })
    return result


def classify_photo(image, quad) -> dict:
    """Amostragem em perspectiva + conjunto gamma/luz local."""
    observed = {t: um.sample_unified(image, quad, t)
                for t in uv_orientation.TRANSFORMS}
    result = classify_by_transform_joint_local(observed)
    result["method"] = "perspective_gamma_radial_local_alternating"
    return result


def evaluate_photo(image, quad, provenance) -> dict:
    """Sessão de uma foto só, conjunta+local, com proveniência."""
    problems = observation_session.validate_provenance(provenance)
    result = classify_photo(image, quad)
    verdict = result["classification"]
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
        "classification": result,
        "sampling": {"method": "perspective_median",
                     "quad": [list(point) for point in quad]},
        "evidence": "D",
        "native_ready": False,
        "note": ("Nenhum veredito eleva evidência sem fonte registrada "
                 "e revisão humana."),
    }


# Subconjunto deliberado: cada foto resgatada custa minutos; os 7
# casos completos do cenário gamma+brilho foram medidos no estágio 1
# (alfa ok 3/7) e estão registrados em docs/MUSE_PROGRESS.md.
HARNESS_CASES = ucr.HARNESS_CASES[:3]
HARNESS_SCENARIOS = {
    "gamma065_brilho80_fora_centro": {
        "gamma": 0.65, "amp": 80.0, "center": (0.3, -0.2),
        "sigma": 0.18},
    "gamma05_sombra07_fora_centro": {
        "gamma": 0.5, "shadow": 0.7, "center": (-0.25, 0.2),
        "sigma": 0.2},
}


def joint_local_report() -> dict:
    """Arnês: alternância gamma+local × só conjunto radial."""
    scenarios = {}
    for name, kwargs in HARNESS_SCENARIOS.items():
        joint_rows, first_rows, accepted, gamma_errors = [], [], 0, []
        for truth in HARNESS_CASES:
            observed = degrade_joint_local(
                um.simulate_by_transform(*truth), **kwargs)
            result = classify_by_transform_joint_local(observed)
            joint_rows.append(uss._judge(truth,
                                         result["classification"]))
            accepted += bool(result["joint_local"].get("accepted"))
            gamma_errors.append(abs(result["gamma_estimate"]
                                    - kwargs["gamma"]))
            first = ujc.classify_by_transform_joint(observed,
                                                    radial=True)
            first_rows.append(uss._judge(truth,
                                         first["classification"]))
        scenarios[name] = {
            "joint_local": uss._counts(joint_rows),
            "joint_radial_only": uss._counts(first_rows),
            "rescues_accepted": accepted,
            "gamma_error_max": round(max(gamma_errors), 4),
        }
    return {
        "target": um.TARGET,
        "cases": len(HARNESS_CASES),
        "scenarios": scenarios,
        "evidence": "D",
        "native_ready": False,
    }


def to_markdown(report=None) -> str:
    report = report or joint_local_report()
    lines = [
        "# Marcador unificado: gamma + luz local (alternância)",
        "",
        ("Evidência D (ferramenta local, arte sintética). Gamma e luz "
         "localizada eram ajustados em módulos separados; juntos "
         "(gamma 0,65 + brilho 80 fora do centro) o conjunto radial "
         "deixa o alfa sem resolução em 4 de 7 casos. "
         "`backend/unified_joint_local.py` alterna: conjunto radial "
         "estima gamma, o resgate local procura o centro do blob na "
         "observação corrigida e gamma é reestimado com o termo "
         "local fixo. Candidato significativo é retido mesmo sem "
         "passar no portão intermediário (o caso gamma 0,5 + sombra "
         "0,7 era descartado aí) e centro/σ são refinados por "
         "descida de coordenadas em toda passagem (até 3, centro "
         "estável para) antes de reestimar gamma — refinar só na "
         "falha aceitava gamma 0,84 com centro grosseiro; se o "
         "portão final falha ou o candidato do estágio 2 nem é "
         "retido, quadrantes, cantos, bordas (±0,45, σ 0,15 e "
         "σ largo 0,28) e centro (σ 0,15/0,2/0,28) são triados "
         "em duas fases (grade grosseira de gamma nas 23 "
         "sementes, completa só nas finalistas — 4 melhores + "
         "margem 4,0; ~183 classificações típicas contra ~391) "
         "e o "
         "melhor é polido (multi-start — o caso rot90 com "
         "sombra estava preso num mínimo local de centro, a "
         "retenção é julgada no gamma enviesado do estágio 1 e "
         "blob de canto/borda/centro, estreito ou difuso, só é "
         "enxergado por semente de centro e σ próximos; sem a "
         "semente larga, blob difuso de canto era resgatado "
         "pelo canto errado, e sem semente central blob difuso "
         "central pontuava como o estágio 1). "
         "Resgate "
         "só com RMSE inicial "
         "> 5 e aceito só se "
         "o RMSE cair a ≤60% com termo local significativo; portão "
         "de saturação na observação original. Hipóteses seguem E; "
         "`native_ready=false`; alvo PPSA38500, 01.002.002, "
         "FW 13.60, entrada 1019, controle 674 intacto."),
        "",
        (f"Arnês sintético: {report['cases']} combinações "
         "representativas por cenário (subconjunto deliberado — cada "
         "foto resgatada custa minutos); contagens por dimensão "
         "(`ok` resolvido correto, `family-ok` ambíguo só na "
         "família, `unresolved` recusa honesta, `WRONG` resolvido "
         "errado), na ordem transformação/canal/alfa."),
        "",
        ("| Cenário | Gamma+local T/C/A | Só conjunto radial T/C/A "
         "| Resgates | Erro gamma máx. |"),
        "|---|---|---|---|---|",
    ]
    for name, data in report["scenarios"].items():
        joint = " / ".join(uss._format_counts(data["joint_local"]))
        first = " / ".join(uss._format_counts(
            data["joint_radial_only"]))
        lines.append(
            f"| {name} | {joint} | {first} | "
            f"{data['rescues_accepted']} | {data['gamma_error_max']} |")
    lines += [
        "",
        ("Leitura registrada no relatório do ciclo em "
         "`docs/MUSE_PROGRESS.md`. Nenhuma dimensão é elevada sem "
         "a fonte registrada da observação."),
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--markdown", action="store_true",
                        help="imprime o documento do arnês conjunto+local")
    args = parser.parse_args()
    report = joint_local_report()
    if args.markdown:
        print(to_markdown(report))
    else:
        print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
