"""Sessão única do marcador unificado: cascata com escalação segura.

Os módulos anteriores formam uma pilha de classificadores cada vez
mais caros e mais robustos (escalar → espacial radial → gamma +
radial + resgate de luz local), mas nenhum ponto de entrada decide
**qual** deles vale para uma foto dada. Rodar sempre o mais caro
custa minutos por foto; rodar sempre o barato é inseguro: medido
neste ciclo (arnês sintético, 7 casos), gamma 0,5 + gradiente 0,4
deixa o classificador escalar **e** o espacial radial prontos para
revisão com o alfa errado (RMSE 14,1 e 10,7 no caso
``alpha_blend_srgb``) — margem acima do portão não basta quando a
degradação não está no modelo.

A cascata aceita um estágio barato somente se ele estiver pronto
(transformação e alfa resolvidos, canal resolvido ou ambíguo só
dentro da família), com RMSE ≤ ``ACCEPT_MAX_RMSE`` e saturação da
observação original ≤10%. O limiar de RMSE é o discriminante
medido: na varredura gamma ∈ {0,65; 0,75; 0,85; 1,2; 1,4} ×
gradiente ∈ {0; 0,4} × 7 casos, nenhum veredito pronto com
RMSE ≤5 estava errado (máximo aceito 4,69), enquanto o pronto-
errado de gamma 0,5 tinha RMSE ≥10,7. Foto ruidosa mas legível
(gradiente 0,8 + balanço + ruído 3: radial pronto e certo com
RMSE 5,6–7,2) escala para o estágio caro — custo de minutos numa
sessão única, preferido a aceitar leitura sem o eixo de gamma.

Estágios: ``plain`` (escalar, ~0,2 s) → ``radial`` (espacial
radial com ganho/offset, ~2 s) → ``shadow`` (resgate por borda
de sombra, degrau de iluminação, ~14 s na foto com sombra e
~34–42 s de triagem recusando nas sem sombra) → ``wrinkle``
(resgate por dobra
de tecido periódica, ~12–25 s) → ``wrinkle_gamma`` (resgate
conjunto dobra+gamma, triagem (gamma, f, θ) ~50 s) →
``shadow_gamma`` (resgate conjunto sombra+gamma, triagem
(gamma, θ, offset, suavidade) ~110 s) → ``shadow_wrinkle``
(resgate conjunto sombra+dobra, triagem alternada) →
``shadow_wrinkle_gamma`` (sombra+dobra+gamma: varredura de
gamma sobre os finalistas recusados do estágio anterior) →
``shadow_wrinkle_local`` (resgate triplo sombra+dobra+brilho
local, portão próprio de três termos) →
``shadow_wrinkle_local_gamma`` (quádruplo: varredura de gamma
sobre os finalistas recusados do triplo) → ``joint_local`` (gamma × radial com resgate de luz local,
dezenas de segundos a minutos). A dobra vem antes do conjunto
porque foto com dobra sem gamma é resolvida em segundos pelo
resgate, enquanto o conjunto (sem termo de dobra) leva minutos
nela; foto com dobra+gamma recusava no resgate sem gamma e
também não é modelada pelo conjunto, então o estágio conjunto
dobra+gamma entra entre os dois, reaproveitando o veredito de
dobra. A borda de sombra entra logo após o radial, antes da
dobra: medido neste ciclo, foto com sombra 0,5 resolve no
resgate em ~14 s e o resgate de dobra nela só recusa após
~22 s (o conjunto dobra+gamma nem é alcançado); em troca,
foto de dobra/dobra+gamma e gamma+gradiente/brilho pagam
~34–42 s de triagem de sombra recusando sem pronto-errado
(controles negativos medidos nos quatro casos; sombra+gamma
0,65 também recusa no resgate simples). O resgate conjunto
sombra+gamma entra depois do dobra+gamma, não logo após a
sombra: medido neste ciclo, a triagem conjunta custa
~107–121 s mesmo recusando (dobra, gamma+gradiente), então
foto de dobra/dobra+gamma — que resolve nos estágios de
dobra — não pode pagá-la; quem paga é só quem já escalaria
ao conjunto (gamma+gradiente/brilho, minutos de qualquer
forma) e a foto sombra+gamma, que em troca paga antes as
triagens de dobra recusando. Aceito em sombra 0,5/45° +
gamma 0,65 (RMSE 2,85, gamma estimado 0,6538); controles
negativos recusam sem pronto-errado (em gamma+gradiente o
finalista pronto tem |a|≈0, barrado pelo portão de
profundidade). O resgate conjunto sombra+dobra
(``shadow_wrinkle``) entra depois do sombra+gamma: sombra
0,5/45° + dobra 0,2 f=5/30° deixava o radial em RMSE 22–26
e recusava em cada resgate isolado e nos conjuntos com
gamma, enquanto os dois termos juntos leem prontos
(RMSE 3,6–3,8 no oráculo); a triagem alternada
sombra→dobra→sombra→dobra acha a bacia na primeira semente
no caso medido. Aceitação exige os dois portões ao mesmo
tempo (|a| ≥0,1 e amplitude ≥0,05), então foto só com um
termo não é aceita nele. Com gamma de captura junto
(``shadow_wrinkle_gamma``), o sem gamma recusa com finalistas
perto dos parâmetros verdadeiros; varrer ln(gamma) sobre eles
(~2,5 s medidos) acha o gamma e a corrigida aceita nos mesmos
portões + score penalizado ≤5 e saturação original ≤10%.
Quem barra no portão de evidência dos dois termos
(gamma+gradiente) não paga a varredura. O resgate triplo
sombra+dobra+brilho local (``shadow_wrinkle_local``) entra
depois dele, antes do conjunto: sombra 0,5 + dobra 0,2 +
brilho amp 40 barra no portão de evidência do sombra+dobra
e o oráculo triplo fica com score penalizado ~5,5 e margem
de alfa 5,78, abaixo do portão genérico (RMSE ≤5, margem
≥6) — por isso este estágio aceita só pelo portão próprio
de três termos (RMSE bruto ≤4, margem de alfa ≥4,5, três
termos significativos, saturação ≤10%), sem marcar o alfa
resolvido; medido aceitando em ~39 s no módulo e recusando
sem pronto-errado em gamma+gradiente (~105 s) e
gamma+brilho 80 (~113 s), custo comparável ao
``shadow_gamma`` e pago só por quem já escalaria ao
conjunto. O quádruplo sombra+dobra+brilho+gamma
(``shadow_wrinkle_local_gamma``) entra logo depois do triplo,
reaproveitando o veredito dele: com gamma 0,65 junto o triplo
recusa (RMSE bruto 5,459, margem de alfa 2,702) e a varredura
de ln(gamma) sobre os finalistas recusados acha o gamma; a
corrigida só aceita pelo portão triplo + RMSE ≤60% do radial
original + saturação original ≤10%, sem marcar o alfa
resolvido. Quem o triplo aceita não paga a varredura; quem
barra sem finalistas também não.
Custo medido no ciclo anterior: foto sem dobra que escala ao
conjunto (gamma+gradiente, gamma+brilho local) paga a triagem
de ~50 s e recusa sem pronto-errado — aceito porque o estágio
seguinte já custa dezenas de segundos a minutos e a classe
dobra+gamma não tinha outro caminho. Os estágios de resgate
(sombra e dobra) só são aceitos com o resgate aceito nos
portões próprios (pronto, RMSE ≤60% do radial, |a| ≥0,1 na
sombra, amplitude ≥0,05 na dobra; nos conjuntos dobra+gamma
e sombra+gamma, também score penalizado ≤5 e saturação da
observação original ≤10%; no sombra+dobra, os dois portões
de termo ao mesmo tempo; no sombra+dobra+gamma, os dois
portões na corrigida + score/saturação) além dos da cascata,
exceto o triplo e o quádruplo, cujo portão próprio substitui
o genérico. O
chamador pode limitar o orçamento com ``max_stage``; se o limite
para antes de uma aceitação, o resultado marca
``escalation_pending`` em vez de fingir conclusão. Divergência
entre um estágio pronto-não-aceito e o veredito final fica
registrada em ``stage_disagreement`` — é o sinal de que a foto
tinha degradação fora do modelo barato.

Evidência da ferramenta: D (local, sintética). Hipóteses seguem E;
``native_ready=false``. Alvo: PPSA38500, 01.002.002, FW 13.60,
entrada 1019, controle 674 intacto, arte sintética.
"""

from __future__ import annotations

import argparse
import json
import math
import time

from . import observation_session, uv_orientation
from . import unified_capture_robustness as ucr
from . import unified_gamma as ug
from . import unified_joint_capture as ujc
from . import unified_joint_local as ujl
from . import unified_marker as um
from . import unified_shadow_edge as use2
from . import unified_shadow_wrinkle as usw2
from . import unified_shadow_wrinkle_local as uswloc
from . import unified_spatial_shading as uss
from . import unified_wrinkle_shading as uws

STAGES = ("plain", "radial", "shadow", "wrinkle",
          "wrinkle_gamma", "shadow_gamma", "shadow_wrinkle",
          "shadow_wrinkle_gamma", "shadow_wrinkle_local",
          "shadow_wrinkle_local_gamma", "joint_local")
# Mesmo valor do gatilho de resgate de luz local: acima dele a foto
# é considerada ilegível para o modelo corrente e merece o próximo.
ACCEPT_MAX_RMSE = ujl.RESCUE_MIN_RMSE
MAX_SATURATED_FRACTION = uss.MAX_SATURATED_FRACTION

# Orçamento sugerido por classe de foto (22/12/2026), a partir dos
# custos medidos dos estágios: plain ~0,2 s, radial ~2 s, sombra
# ~14 s (triagem recusando 34-42 s), dobra 12-25 s, dobra+gamma
# ~50 s, sombra+gamma 107-121 s, triplo 39 s aceitando e
# 105-113 s recusando, negativo gamma+gradiente ~586 s até o
# quádruplo. Cada orçamento cobre a classe esperada com folga
# para as triagens anteriores recusando, sem pagar a cascata
# inteira quando a classe não promete o estágio caro; estourar
# devolve escalation_pending, nunca pronto fingido.
PHOTO_CLASS_BUDGETS_S = {
    # Limpa/balanço: plain ou radial resolvem.
    "limpa": 15.0,
    # Um termo espacial: sombra ou dobra (com triagens prévias).
    "termo_unico": 90.0,
    # Gamma com sombra ou dobra: triagens conjuntas.
    "gamma_composto": 300.0,
    # Sombra+dobra (+brilho/gamma): resgates duplo/triplo/quádruplo.
    "combinada": 600.0,
    # Sem classe conhecida: cascata completa, incl. negativos caros.
    "desconhecida": 1200.0,
}


def suggested_time_budget_s(photo_class):
    """Orçamento sugerido (s) para a classe de foto dada."""
    _check(photo_class in PHOTO_CLASS_BUDGETS_S,
           "photo_class deve ser uma de "
           f"{tuple(PHOTO_CLASS_BUDGETS_S)}: {photo_class}")
    return PHOTO_CLASS_BUDGETS_S[photo_class]


def _check_audit_consistency(name, result, budget, elapsed):
    """Recusa resultado internamente contraditório p/ a auditoria.

    Proveniência (classe + orçamento) não basta: um resultado com
    ``budget_exceeded`` em 1 s, aceito no estágio final e sem
    escalação pendente passava como medição dentro da classe,
    embora a cascata nunca produza essa combinação — orçamento
    estourado implica elapsed ≥ orçamento, estágio pulado, nenhum
    aceito e escalação pendente. Campos ausentes seguem aceitos
    (medição mínima); presentes, têm de concordar entre si e com
    o histórico de estágios.
    """
    accepted_stage = result.get("accepted_stage")
    _check(accepted_stage is None or accepted_stage in STAGES,
           f"accepted_stage de {name} inválido: {accepted_stage}")
    exceeded = bool(result.get("budget_exceeded"))
    max_stage = result.get("max_stage")
    if max_stage is not None:
        _check(max_stage in STAGES,
               f"max_stage de {name} inválido: {max_stage}")
        # Cascata truncada por max_stage sem aceitar e sem
        # estourar não mediu a classe: os estágios caros nem
        # foram tentados, mas o elapsed curto passaria como
        # dentro da classe. Aceitando, o custo é completo;
        # estourando, já é violação.
        _check(max_stage == STAGES[-1]
               or accepted_stage is not None or exceeded,
               f"{name} truncou a cascata em {max_stage} sem "
               "aceitar: não mediu o custo da classe")
        # Escalação pendente na cascata completa só vem de
        # orçamento estourado; sem estouro ela rodou até o fim.
        _check(not (max_stage == STAGES[-1] and not exceeded
                    and result.get("escalation_pending")),
               f"{name} tem escalação pendente sem estouro na "
               "cascata completa")
    # Sem max_stage registrado vale o mesmo: escalação pendente
    # sem estouro ou é impossível (cascata completa) ou é
    # truncamento sem aceite, que não mediu a classe.
    _check(not (not exceeded
                and result.get("escalation_pending")),
           f"{name} tem escalação pendente sem estouro: "
           "cascata truncada sem aceitar não mede a classe")
    # Estágios permitidos: até max_stage (cascata completa sem
    # ele). Aceite, histórico ou pulado além disso — ou pulado
    # que não é o sufixo final dos permitidos — é combinação que
    # a cascata nunca produz: estágio nem rodou nem foi pulado,
    # ou rodou fora do orçamento de estágios pedido.
    allowed = STAGES[:STAGES.index(max_stage) + 1] \
        if max_stage is not None else STAGES
    _check(accepted_stage is None or accepted_stage in allowed,
           f"{name} aceitou em {accepted_stage}, além do "
           f"max_stage {allowed[-1]}")
    skipped = result.get("skipped_stages")
    if skipped is not None:
        # O primeiro estágio sempre roda (o orçamento só barra
        # começar estágio novo), então pulado nunca inclui plain
        # nem todos os permitidos.
        suffix = (
            isinstance(skipped, (list, tuple))
            and all(stage in STAGES for stage in skipped)
            and (not skipped
                 or (len(skipped) < len(allowed)
                     and list(skipped)
                     == list(allowed[len(allowed)
                                     - len(skipped):]))))
        _check(suffix,
               f"skipped_stages de {name} não é sufixo da "
               f"cascata permitida: {skipped}")
        _check(bool(skipped) == exceeded,
               f"skipped_stages de {name} discorda de "
               f"budget_exceeded={exceeded}: {skipped}")
    if exceeded:
        _check(elapsed >= budget - 0.001,
               f"{name} estourou o orçamento em {elapsed} s, "
               f"abaixo dos {budget} s da classe")
        _check(accepted_stage is None,
               f"{name} estourou o orçamento mas aceitou em "
               f"{accepted_stage}")
        _check(result.get("escalation_pending", True) is True,
               f"{name} estourou o orçamento sem escalação "
               "pendente")
    if accepted_stage is not None:
        _check(result.get("escalation_pending", False) is False,
               f"{name} aceitou em {accepted_stage} com escalação "
               "pendente")
    history = result.get("stage_history")
    if history is not None:
        _check(isinstance(history, (list, tuple))
               and bool(history)
               and len(history) <= len(allowed)
               and all(isinstance(r, dict) for r in history)
               and [r.get("stage") for r in history]
               == list(STAGES[:len(history)]),
               f"stage_history de {name} não é prefixo da cascata")
        # Sem aceite e sem estouro a cascata roda todos os
        # permitidos; histórico curto aí mediu só parte do custo.
        # Estourando, ao menos um permitido ficou sem rodar.
        _check(accepted_stage is not None or exceeded
               or len(history) == len(allowed),
               f"histórico de {name} para em "
               f"{history[-1].get('stage')} sem aceitar nem "
               "estourar: não mediu a cascata permitida")
        _check(not exceeded or len(history) < len(allowed),
               f"{name} estourou mas o histórico cobre todos os "
               "estágios permitidos")
        stage_total = 0.0
        for index, record in enumerate(history):
            # Histórico presente é alegação de proveniência: a
            # cascata sempre grava elapsed_s e accepted por
            # registro; sem eles a soma e o aceite são chute.
            _check("elapsed_s" in record
                   and "accepted" in record,
                   f"registro de estágio de {name} sem "
                   "elapsed_s/accepted")
            # Estágio novo só começa antes do orçamento: soma
            # dos anteriores já no orçamento implicaria pulado,
            # não executado (tolerância p/ arredondamento).
            _check(index == 0
                   or stage_total < budget + 0.01,
                   f"estágio {record.get('stage')} de {name} "
                   f"começou aos {stage_total:.3f} s, já no "
                   f"orçamento de {budget} s: teria sido pulado")
            stage_elapsed = record.get("elapsed_s", 0.0)
            _check(isinstance(stage_elapsed, (int, float))
                   and not isinstance(stage_elapsed, bool)
                   and math.isfinite(stage_elapsed)
                   and stage_elapsed >= 0,
                   f"elapsed_s de estágio de {name} inválido: "
                   f"{stage_elapsed}")
            stage_total += float(stage_elapsed)
            _check(isinstance(record["accepted"], bool),
                   f"accepted de estágio de {name} deve ser bool")
        _check(stage_total <= elapsed + 0.01,
               f"estágios de {name} somam {stage_total:.3f} s, "
               f"acima do elapsed total {elapsed} s")
        # A cascata para no primeiro aceite: aceite fora do
        # último registro do histórico é combinação impossível.
        _check(not any(r.get("accepted") for r in history[:-1]),
               f"histórico de {name} aceita antes do último "
               "estágio executado")
        # Estágio pulado começa onde o histórico termina: sem
        # isso há estágio que nem rodou nem foi pulado (ou os
        # dois).
        if skipped:
            _check(len(history) == STAGES.index(skipped[0]),
                   f"histórico de {name} não termina onde os "
                   f"pulados começam: {skipped}")
        if accepted_stage is not None:
            _check(bool(history)
                   and history[-1].get("stage") == accepted_stage
                   and history[-1].get("accepted", True) is True,
                   f"histórico de {name} não termina aceitando em "
                   f"{accepted_stage}")
        elif history:
            _check(not any(r.get("accepted") for r in history),
                   f"histórico de {name} aceita estágio sem "
                   "accepted_stage")


def audit_photo_class_budgets(scenarios) -> dict:
    """Confere se cenários medidos estouram a própria classe.

    ``scenarios`` é iterável de ``(nome, classe, resultado)`` com o
    resultado de ``classify_by_transform_cascade`` rodado com
    ``time_budget_s=classe``. O orçamento só impede *começar* um
    estágio novo, então o tempo total pode passar do orçamento
    quando o estágio em curso é caro: a auditoria separa
    ``over_budget`` (elapsed > orçamento da classe) de
    ``budget_exceeded`` (estágios pulados) e devolve as violações
    para recalibrar ``PHOTO_CLASS_BUDGETS_S`` com medição, não
    palpite. Não aceita nem recusa leitura: só mede custo.
    """
    rows = []
    seen_names = set()
    for name, photo_class, result in scenarios:
        # Nome repetido contaria a mesma medição duas vezes na
        # recalibração e tornaria violações ambíguas.
        _check(name not in seen_names,
               f"cenário duplicado na auditoria: {name}")
        seen_names.add(name)
        budget = suggested_time_budget_s(photo_class)
        _check(isinstance(result, dict)
               and isinstance(result.get("elapsed_s"),
                              (int, float))
               and not isinstance(result.get("elapsed_s"), bool)
               and math.isfinite(result["elapsed_s"])
               and result["elapsed_s"] >= 0,
               f"resultado sem elapsed_s válido: {name}")
        _check(result.get("photo_class") == photo_class,
               f"resultado de {name} não rodou com a classe "
               f"{photo_class}: {result.get('photo_class')}")
        # O rótulo da classe não basta: um resultado rodado com
        # orçamento maior (ou sem orçamento registrado) não pulou
        # os estágios que a classe pularia, então auditá-lo como
        # se fosse da classe aprovaria custo não medido nela.
        _check(isinstance(result.get("time_budget_s"),
                          (int, float))
               and not isinstance(result.get("time_budget_s"),
                                  bool)
               and math.isfinite(result["time_budget_s"])
               and float(result["time_budget_s"]) == budget,
               f"resultado de {name} sem o orçamento da classe "
               f"{photo_class} ({budget} s): "
               f"{result.get('time_budget_s')}")
        for flag in ("budget_exceeded", "escalation_pending"):
            _check(flag not in result
                   or isinstance(result[flag], bool),
                   f"{flag} de {name} deve ser bool: "
                   f"{result.get(flag)}")
        elapsed = float(result["elapsed_s"])
        _check_audit_consistency(name, result, budget, elapsed)
        rows.append({
            "scenario": name,
            "photo_class": photo_class,
            "budget_s": budget,
            "elapsed_s": round(elapsed, 3),
            "headroom_s": round(budget - elapsed, 3),
            "over_budget": elapsed > budget,
            "budget_exceeded": bool(result.get("budget_exceeded")),
            "accepted_stage": result.get("accepted_stage"),
            # Ausente, deriva do estouro (aceite e truncamento
            # sem aceite já foram recusados acima): reportar
            # False num estourado esconderia a escalação.
            "escalation_pending": bool(result.get(
                "escalation_pending",
                result.get("budget_exceeded"))),
        })
    violations = [r for r in rows if r["over_budget"]]
    # all_within_class só fala das classes medidas: sem a cobertura,
    # auditar só "limpa" pareceria validar os cinco orçamentos.
    covered = [c for c in PHOTO_CLASS_BUDGETS_S
               if any(r["photo_class"] == c for r in rows)]
    return {
        "scenarios": rows,
        "violations": violations,
        "all_within_class": not violations,
        "classes_covered": covered,
        "classes_missing": [c for c in PHOTO_CLASS_BUDGETS_S
                            if c not in covered],
        "tightest": (min(rows, key=lambda r: r["headroom_s"])
                     if rows else None),
        "evidence": "D",
        "native_ready": False,
    }


class UnifiedSessionError(ValueError):
    """Observação ou orçamento inválidos para a cascata."""


def _check(condition, message):
    if not condition:
        raise UnifiedSessionError(message)


def _ready(verdict) -> bool:
    dimensions = verdict["dimensions"]
    return bool(
        dimensions["transform"]["resolved"]
        and dimensions["alpha"]["resolved"]
        and (dimensions["channel"]["resolved"]
             or verdict.get("channel_family_ambiguity")))


def _acceptance(stage, verdict, observed_by_transform):
    """(aceito, motivo, fração saturada) para um estágio barato."""
    if stage == "plain":
        saturated = ujc._original_saturated_fraction(
            observed_by_transform, verdict["best"]["transform"])
    else:
        # No resgate dobra+gamma a saturação que vale é a da
        # observação original, não a da corrigida pelo gamma.
        saturated = verdict.get(
            "saturated_fraction_original",
            verdict.get("saturated_fraction", 0.0))
    if not _ready(verdict):
        return False, "not_ready", round(saturated, 3)
    if verdict["best"]["rmse"] > ACCEPT_MAX_RMSE:
        return False, "rmse_above_accept_gate", round(saturated, 3)
    if saturated > MAX_SATURATED_FRACTION:
        return False, "saturation_above_gate", round(saturated, 3)
    return True, "ready_within_gates", round(saturated, 3)


def _record(stage, verdict, accepted, reason, saturated,
            elapsed_s=0.0):
    return {
        "stage": stage,
        "verdict": verdict["verdict"],
        # No triplo o alfa não é marcado resolvido; pronto
        # aqui significa aceito pelo portão de três termos.
        "ready": _ready(verdict) or (
            stage in ("shadow_wrinkle_local",
                      "shadow_wrinkle_local_gamma") and accepted),
        "best": verdict["best"],
        "accepted": accepted,
        "reason": reason,
        "saturated_fraction": saturated,
        "elapsed_s": round(elapsed_s, 3),
    }


def classify_by_transform_cascade(observed_by_transform,
                                  max_stage="joint_local",
                                  time_budget_s=None,
                                  _clock=time.monotonic) -> dict:
    """Escala plain → radial → shadow → wrinkle → wrinkle_gamma
    → shadow_gamma → shadow_wrinkle → shadow_wrinkle_gamma
    → shadow_wrinkle_local → shadow_wrinkle_local_gamma
    → joint_local até aceitar.

    Devolve o veredito do estágio aceito (ou do último executado),
    o histórico de estágios com o motivo de cada escalação e, quando
    o orçamento ``max_stage`` interrompe antes da aceitação,
    ``escalation_pending=True``.
    """
    _check(isinstance(observed_by_transform, dict)
           and set(observed_by_transform)
           == set(uv_orientation.TRANSFORMS),
           "Observação deve trazer as 8 transformações candidatas.")
    _check(max_stage in STAGES,
           f"max_stage deve ser um de {STAGES}: {max_stage}")
    photo_class = None
    if isinstance(time_budget_s, str):
        photo_class = time_budget_s
        time_budget_s = suggested_time_budget_s(photo_class)
    _check(time_budget_s is None
           or (isinstance(time_budget_s, (int, float))
               and not isinstance(time_budget_s, bool)
               and math.isfinite(time_budget_s)
               and time_budget_s >= 0),
           "time_budget_s deve ser >= 0, None ou classe de foto "
           f"{tuple(PHOTO_CLASS_BUDGETS_S)}: {time_budget_s}")
    allowed = STAGES[:STAGES.index(max_stage) + 1]
    history = []
    radial_verdict = None
    shadow_verdict = None
    wrinkle_verdict = None
    shadow_wrinkle_verdict = None
    triple_verdict = None
    final = None
    accepted_stage = None
    gamma_estimate = None
    started = _clock()
    budget_exceeded = False
    skipped_stages = []
    for index, stage in enumerate(allowed):
        if (index and time_budget_s is not None
                and _clock() - started >= time_budget_s):
            budget_exceeded = True
            skipped_stages = list(allowed[index:])
            break
        stage_started = _clock()
        if stage == "plain":
            verdict = um.classify_by_transform(observed_by_transform)
        elif stage == "radial":
            verdict = uss.classify_by_transform(
                observed_by_transform, radial=True)
            radial_verdict = verdict
        elif stage == "shadow":
            # Reaproveita o radial já calculado; o resgate devolve
            # o próprio radial quando não aceita.
            verdict = use2.classify_by_transform_shadow(
                observed_by_transform, plain=radial_verdict)
            shadow_verdict = verdict
        elif stage == "wrinkle":
            # Reaproveita o radial já calculado; o resgate devolve
            # o próprio radial quando não aceita.
            verdict = uws.classify_by_transform_wrinkle(
                observed_by_transform, plain=radial_verdict)
            wrinkle_verdict = verdict
        elif stage == "wrinkle_gamma":
            # Reaproveita o veredito de dobra; o resgate conjunto
            # só tria (gamma, f, θ) porque o sem gamma recusou.
            verdict = uws.classify_by_transform_wrinkle_gamma(
                observed_by_transform,
                wrinkle_verdict=wrinkle_verdict)
            gamma_estimate = verdict.get("gamma_estimate")
        elif stage == "shadow_wrinkle":
            # Reaproveita o radial já calculado; sombra+dobra
            # juntas recusavam em cada resgate isolado e nos
            # conjuntos com gamma. Fica após shadow_gamma pelo
            # custo da triagem alternada recusando.
            verdict = usw2.classify_by_transform_shadow_wrinkle(
                observed_by_transform, plain=radial_verdict)
            shadow_wrinkle_verdict = verdict
        elif stage == "shadow_wrinkle_gamma":
            # Reaproveita o veredito sombra+dobra; só varre gamma
            # sobre os finalistas se ele tentou e recusou.
            verdict = usw2.\
                classify_by_transform_shadow_wrinkle_gamma(
                    observed_by_transform,
                    shadow_wrinkle_verdict=shadow_wrinkle_verdict)
            gamma_estimate = verdict.get("gamma_estimate")
        elif stage == "shadow_wrinkle_local":
            # Reaproveita o radial já calculado; aceitação só
            # pelo portão próprio de três termos (o genérico
            # rejeitaria score penalizado ~5,5 e margem 5,78).
            verdict = uswloc.\
                classify_by_transform_shadow_wrinkle_local(
                    observed_by_transform, plain=radial_verdict)
            triple_verdict = verdict
        elif stage == "shadow_wrinkle_local_gamma":
            # Reaproveita o veredito triplo; só varre gamma
            # sobre os finalistas se ele tentou e recusou.
            # Aceitação só pelo portão quádruplo (triplo na
            # corrigida + RMSE/saturação originais).
            verdict = uswloc.\
                classify_by_transform_shadow_wrinkle_local_gamma(
                    observed_by_transform,
                    triple_verdict=triple_verdict)
            gamma_estimate = verdict.get("gamma_estimate")
        elif stage == "shadow_gamma":
            # Reaproveita o veredito de sombra; o resgate conjunto
            # só tria (gamma, θ, offset, suavidade) porque o sem
            # gamma recusou. Fica após dobra+gamma pelo custo
            # medido da triagem recusando (~110 s).
            verdict = use2.classify_by_transform_shadow_gamma(
                observed_by_transform,
                shadow_verdict=shadow_verdict)
            gamma_estimate = verdict.get("gamma_estimate")
        else:
            result = ujl.classify_by_transform_joint_local(
                observed_by_transform)
            verdict = result["classification"]
            gamma_estimate = result["gamma_estimate"]
        if stage == "joint_local":
            # Estágio final: os portões internos (gamma, resgate,
            # saturação na observação original) já decidiram; não
            # há estágio acima para onde escalar.
            saturated = verdict.get("saturated_fraction_original",
                                    verdict.get("saturated_fraction",
                                                0.0))
            accepted = _ready(verdict)
            reason = ("final_stage_ready" if accepted
                      else "final_stage_not_ready")
        elif stage in ("shadow_wrinkle_local",
                       "shadow_wrinkle_local_gamma"):
            saturated = round(verdict.get(
                "saturated_fraction_original",
                verdict.get("saturated_fraction", 0.0)), 3)
            rescue_key = stage + "_rescue"
            accepted = bool(verdict.get(
                rescue_key, {}).get("accepted"))
            reason = (stage + "_gate" if accepted
                      else stage + "_gate_not_accepted")
        else:
            accepted, reason, saturated = _acceptance(
                stage, verdict, observed_by_transform)
            if stage == "shadow" and accepted and not verdict.get(
                    "shadow_rescue", {}).get("accepted"):
                accepted = False
                reason = "shadow_rescue_not_accepted"
            if stage == "wrinkle" and accepted and not verdict.get(
                    "wrinkle_rescue", {}).get("accepted"):
                # Pronto sem resgate aceito é o radial de novo (ou
                # dobra abaixo dos portões próprios): não aceita
                # neste estágio, escala.
                accepted = False
                reason = "wrinkle_rescue_not_accepted"
            if stage == "wrinkle_gamma" and accepted \
                    and not verdict.get(
                        "wrinkle_gamma_rescue", {}).get("accepted"):
                accepted = False
                reason = "wrinkle_gamma_rescue_not_accepted"
            if stage == "shadow_gamma" and accepted \
                    and not verdict.get(
                        "shadow_gamma_rescue", {}).get("accepted"):
                accepted = False
                reason = "shadow_gamma_rescue_not_accepted"
            if stage == "shadow_wrinkle" and accepted \
                    and not verdict.get(
                        "shadow_wrinkle_rescue", {}).get("accepted"):
                accepted = False
                reason = "shadow_wrinkle_rescue_not_accepted"
            if stage == "shadow_wrinkle_gamma" and accepted \
                    and not verdict.get(
                        "shadow_wrinkle_gamma_rescue", {}
                        ).get("accepted"):
                accepted = False
                reason = "shadow_wrinkle_gamma_rescue_not_accepted"
        history.append(_record(stage, verdict, accepted, reason,
                               saturated,
                               _clock() - stage_started))
        final = verdict
        if accepted:
            accepted_stage = stage
            break
    escalation_pending = (
        accepted_stage is None
        and (allowed[-1] != STAGES[-1] or budget_exceeded))
    disagreement = None
    for record in history[:-1]:
        if record["ready"] and (
                record["best"]["transform"]
                != final["best"]["transform"]
                or record["best"]["alpha"] != final["best"]["alpha"]):
            disagreement = {
                "stage": record["stage"],
                "stage_best": record["best"],
                "final_best": final["best"],
            }
            break
    return {
        "target": um.TARGET,
        "slot": 4,
        "control_entry_untouched": 674,
        "classification": final,
        "accepted_stage": accepted_stage,
        "max_stage": max_stage,
        "escalation_pending": escalation_pending,
        "time_budget_s": time_budget_s,
        "photo_class": photo_class,
        "elapsed_s": round(_clock() - started, 3),
        "budget_exceeded": budget_exceeded,
        "skipped_stages": skipped_stages,
        "stage_history": history,
        "stage_disagreement": disagreement,
        "gamma_estimate": gamma_estimate,
        "method": ("cascade_plain_radial_shadow_wrinkle_"
                   "wrinkle_gamma_shadow_gamma_shadow_wrinkle_"
                   "shadow_wrinkle_gamma_shadow_wrinkle_local_"
        "shadow_wrinkle_local_gamma_joint_local"),
        "evidence": "D",
        "native_ready": False,
        "note": ("Estágio barato só é aceito pronto, com RMSE "
                 f"≤{ACCEPT_MAX_RMSE} e saturação ≤"
                 f"{MAX_SATURATED_FRACTION:.0%}; margem sozinha não "
                 "aceita, porque gamma+gradiente já produziu "
                 "pronto-errado com margem acima do portão. "
                 "Hipóteses seguem E sem fonte registrada."),
    }


def classify_photo(image, quad, max_stage="joint_local",
                   time_budget_s=None) -> dict:
    """Amostragem em perspectiva (uma vez) + cascata."""
    observed = {t: um.sample_unified(image, quad, t)
                for t in uv_orientation.TRANSFORMS}
    result = classify_by_transform_cascade(
        observed, max_stage=max_stage,
        time_budget_s=time_budget_s)
    result["method"] = (
        "perspective_cascade_plain_radial_shadow_wrinkle_"
        "wrinkle_gamma_shadow_gamma_shadow_wrinkle_"
        "shadow_wrinkle_gamma_shadow_wrinkle_local_"
        "shadow_wrinkle_local_gamma_joint_local")
    return result


def evaluate_photo(image, quad, provenance,
                   max_stage="joint_local",
                   time_budget_s=None) -> dict:
    """Sessão de uma foto só, em cascata, com proveniência."""
    problems = observation_session.validate_provenance(provenance)
    result = classify_photo(image, quad, max_stage=max_stage,
                            time_budget_s=time_budget_s)
    verdict = result["classification"]
    if problems:
        session_verdict = "blocked_provenance"
    elif verdict["verdict"] == "incompatible":
        session_verdict = "incompatible"
    elif result["escalation_pending"]:
        session_verdict = "inconclusive_escalation_pending"
    elif _ready(verdict) or result["accepted_stage"] is not None:
        # Aceito no triplo sem alfa resolvido também é pronto
        # para revisão, pelo portão de três termos.
        session_verdict = "ready_for_review"
    else:
        session_verdict = "inconclusive"
    return {
        "target": um.TARGET,
        "verdict": session_verdict,
        "provenance_problems": problems,
        "accepted_stage": result["accepted_stage"],
        "max_stage": result["max_stage"],
        "escalation_pending": result["escalation_pending"],
        "budget_exceeded": result["budget_exceeded"],
        "time_budget_s": result["time_budget_s"],
        "photo_class": result["photo_class"],
        "skipped_stages": result["skipped_stages"],
        "elapsed_s": result["elapsed_s"],
        "stage_history": result["stage_history"],
        "stage_disagreement": result["stage_disagreement"],
        "gamma_estimate": result["gamma_estimate"],
        "classification": verdict,
        "sampling": {"method": "perspective_median",
                     "quad": [list(point) for point in quad]},
        "evidence": "D",
        "native_ready": False,
        "note": ("Nenhum veredito eleva evidência sem fonte registrada "
                 "e revisão humana."),
    }


# Arnês do relatório: o cenário com resgate custa minutos por caso,
# por isso roda só o primeiro caso; os demais rodam 3.
HARNESS = (
    ("limpo", lambda o: o, 3),
    ("balanco_branco",
     lambda o: ucr.degrade(o, gains=(1.15, 1.0, 0.82)), 3),
    ("gamma05_gradiente04",
     lambda o: ujc.degrade_joint(o, gamma=0.5, gx=0.4, gy=0.2), 3),
    ("dobra_0.2_f5_30graus",
     lambda o: uws.degrade_wrinkle(
         o, amplitude=0.2, freq=5.0, angle_deg=30.0, noise=2.0), 3),
    ("dobra_gamma065",
     lambda o: ug.apply_gamma(
         uws.degrade_wrinkle(o, amplitude=0.2, freq=5.0,
                             angle_deg=30.0, noise=2.0), 0.65), 3),
    ("sombra_0.5_45graus",
     lambda o: use2.degrade_shadow(
         o, depth=0.5, angle_deg=45.0, offset=0.1,
         softness=0.01, noise=2.0), 3),
    ("sombra_gamma065",
     lambda o: ug.apply_gamma(
         use2.degrade_shadow(o, depth=0.5, angle_deg=45.0,
                             offset=0.1, softness=0.01,
                             noise=2.0), 0.65), 1),
    ("sombra_dobra",
     lambda o: usw2.degrade_shadow_wrinkle(o, noise=2.0), 1),
    ("sombra_dobra_gamma065",
     lambda o: ug.apply_gamma(
         usw2.degrade_shadow_wrinkle(o, noise=2.0), 0.65), 1),
    ("sombra_dobra_brilho40",
     lambda o: uswloc.degrade_shadow_wrinkle_local(
         o, amp=40.0), 1),
    ("sombra_dobra_brilho40_gamma065",
     lambda o: ug.apply_gamma(
         uswloc.degrade_shadow_wrinkle_local(o, amp=40.0),
         0.65), 1),
    ("gamma065_brilho80",
     lambda o: ujl.degrade_joint_local(
         o, gamma=0.65, amp=80.0, center=(0.3, -0.2), sigma=0.18), 1),
)


def cascade_report() -> dict:
    """Arnês sintético: estágio aceito × verdade, por cenário."""
    scenarios = {}
    for name, degrade, count in HARNESS:
        rows = []
        for truth in ucr.HARNESS_CASES[:count]:
            observed = degrade(um.simulate_by_transform(*truth))
            result = classify_by_transform_cascade(observed)
            judged = uss._judge(truth, result["classification"])
            rows.append({
                "truth": list(truth),
                "accepted_stage": result["accepted_stage"],
                "stages_run": [r["stage"]
                               for r in result["stage_history"]],
                "judged": judged,
                "disagreement": result["stage_disagreement"]
                is not None,
            })
        scenarios[name] = rows
    return {
        "target": um.TARGET,
        "accept_max_rmse": ACCEPT_MAX_RMSE,
        "scenarios": scenarios,
        "evidence": "D",
        "native_ready": False,
    }


def to_markdown(report=None) -> str:
    report = report or cascade_report()
    lines = [
        "# Sessão em cascata do marcador unificado",
        "",
        ("Evidência D (ferramenta local, arte sintética). Um estágio "
         "barato só é aceito pronto para revisão, com RMSE "
         f"≤{report['accept_max_rmse']} e saturação ≤10%: margem "
         "acima do portão não basta, porque gamma 0,5 + gradiente "
         "0,4 já deixou os estágios escalar e radial prontos com o "
         "alfa errado (RMSE 14,1/10,7). Na varredura de gamma "
         "0,65–1,4 × gradiente 0/0,4 × 7 casos nenhum pronto com "
         "RMSE ≤5 estava errado. Logo após o radial entra o "
         "resgate de borda de sombra (`shadow`, degrau de "
         "iluminação: ~14 s resolvendo foto com sombra 0,5, "
         "~34–42 s de triagem recusando sem pronto-errado em "
         "dobra, dobra+gamma, gamma+gradiente e gamma+brilho; "
         "sombra+gamma recusa no resgate simples). Entre ele e o "
         "conjunto entra "
         "o resgate de dobra de tecido (`wrinkle`, ~12–25 s) e o "
         "resgate conjunto dobra+gamma (`wrinkle_gamma`, triagem "
         "~50 s): foto com dobra sem gamma resolve no primeiro, "
         "foto com dobra+gamma no segundo, em vez de levar "
         "minutos no conjunto, que não modela a dobra; foto sem "
         "dobra que escala ao conjunto paga a triagem e recusa "
         "sem pronto-errado (medido gamma+gradiente e "
         "gamma+brilho local). Por último antes do conjunto, o "
         "resgate sombra+gamma (`shadow_gamma`, triagem ~110 s "
         "mesmo recusando em dobra e gamma+gradiente, sem "
         "pronto-errado): fica depois de dobra+gamma para foto "
         "de dobra não pagá-lo; sombra 0,5 + gamma 0,65 aceita "
         "nele (RMSE 2,85, gamma estimado 0,6538). Por fim, o "
         "resgate sombra+dobra (`shadow_wrinkle`, triagem "
         "alternada): sombra 0,5 + dobra 0,2 deixava o radial "
         "em RMSE 22–26 e recusava em cada resgate isolado; "
         "com os dois termos a leitura volta pronta, e a "
         "aceitação exige os dois portões de termo ao mesmo "
         "tempo. Depois dele, o sombra+dobra+gamma "
         "(`shadow_wrinkle_gamma`) varre ln(gamma) sobre os "
         "finalistas recusados do sombra+dobra (~2,5 s) e "
         "classifica a observação corrigida nos mesmos "
         "portões + score penalizado ≤5 e saturação original "
         "≤10%; quem barra no portão de evidência dos dois "
         "termos não paga a varredura. Depois dele, o resgate "
         "triplo sombra+dobra+brilho local "
         "(`shadow_wrinkle_local`): sombra 0,5 + dobra 0,2 + "
         "brilho amp 40 aceita pelo portão próprio de três "
         "termos (RMSE bruto ≤4, margem de alfa ≥4,5, três "
         "termos significativos) sem marcar o alfa resolvido, "
         "porque o score penalizado ~5,5 e a margem 5,78 ficam "
         "abaixo do portão genérico; negativos "
         "gamma+gradiente e gamma+brilho 80 recusam sem "
         "pronto-errado em ~105–113 s no módulo, antes do "
         "conjunto. Depois dele, o quádruplo "
         "sombra+dobra+brilho+gamma "
         "(`shadow_wrinkle_local_gamma`) varre ln(gamma) sobre "
         "os finalistas recusados do triplo e aceita só pelo "
         "portão triplo na corrigida + RMSE ≤60% do radial "
         "original + saturação original ≤10%, sem marcar o "
         "alfa resolvido; quem o triplo aceita não paga a "
         "varredura."),
        "",
        ("| Cenário | Casos | Estágio aceito | Transformação | "
         "Alfa | Divergência de estágio |"),
        "|---|---:|---|---|---|---|",
    ]
    for name, rows in report["scenarios"].items():
        stages = ", ".join(
            f"{stage}×{sum(1 for r in rows if r['accepted_stage'] == stage)}"
            for stage in STAGES
            if any(r["accepted_stage"] == stage for r in rows))
        unresolved = sum(1 for r in rows
                         if r["accepted_stage"] is None)
        if unresolved:
            stages = (stages + ", " if stages else "") \
                + f"nenhum×{unresolved}"
        for dimension in ("transform", "alpha"):
            counts = {}
            for row in rows:
                value = row["judged"][dimension]
                counts[value] = counts.get(value, 0) + 1
            if dimension == "transform":
                transform_counts = counts
            else:
                alpha_counts = counts
        lines.append(
            f"| {name} | {len(rows)} | {stages} | "
            f"{transform_counts} | {alpha_counts} | "
            f"{sum(1 for r in rows if r['disagreement'])} |")
    lines += [
        "",
        ("Orçamento limitado (`max_stage`) sem aceitação devolve "
         "`escalation_pending`, nunca um pronto fingido. Hipóteses "
         "seguem E; `native_ready=false`; controle 674 intacto."),
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", action="store_true",
                        help="imprime docs/UNIFIED_SESSION.md")
    args = parser.parse_args()
    if args.report:
        print(to_markdown())
    else:
        observed = um.simulate_by_transform(
            "identity", "slot4_direct_rgb", "alpha_blend_srgb")
        print(json.dumps(classify_by_transform_cascade(observed),
                         indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
