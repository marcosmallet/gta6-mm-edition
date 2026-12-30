"""Testes da cascata plain → radial → shadow → wrinkle →
wrinkle_gamma → shadow_gamma → shadow_wrinkle →
shadow_wrinkle_gamma → shadow_wrinkle_local →
shadow_wrinkle_local_gamma → joint_local.

Subconjunto deliberado: o cenário gamma+gradiente escala até o
estágio conjunto (dezenas de segundos); o arnês completo vive no
relatório (docs/UNIFIED_SESSION.md), não na suíte.
"""

import pytest

from backend import perspective_sampling
from backend import unified_capture_robustness as ucr
from backend import unified_gamma as ug
from backend import unified_joint_capture as ujc
from backend import unified_joint_local as ujl
from backend import unified_marker as um
from backend import unified_session as use
from backend import unified_shadow_edge as use2
from backend import unified_shadow_wrinkle as usw2
from backend import unified_shadow_wrinkle_local as uswloc
from backend import unified_spatial_shading as uss
from backend import unified_wrinkle_shading as uws

BLEND_SRGB = ("identity", "slot4_direct_rgb", "alpha_blend_srgb")
PROVENANCE = {
    "source_kind": "synthetic_local",
    "variant": "white",
    "entry": 1019,
    "control_untouched": True,
    "synthetic_art": True,
    "recorded_by": "test_unified_session",
    "recorded_at": "local",
}


def test_cascade_validates_input():
    with pytest.raises(use.UnifiedSessionError):
        use.classify_by_transform_cascade({})
    with pytest.raises(use.UnifiedSessionError):
        use.classify_by_transform_cascade(
            um.simulate_by_transform(*BLEND_SRGB), max_stage="turbo")


def test_clean_photo_accepted_at_plain_stage():
    result = use.classify_by_transform_cascade(
        um.simulate_by_transform(*BLEND_SRGB))
    assert result["accepted_stage"] == "plain"
    assert [r["stage"] for r in result["stage_history"]] == ["plain"]
    assert result["escalation_pending"] is False
    assert result["stage_disagreement"] is None
    judged = uss._judge(BLEND_SRGB, result["classification"])
    assert judged["transform"] == "ok"
    assert judged["alpha"] == "ok"
    assert result["native_ready"] is False
    assert result["control_entry_untouched"] == 674


def test_white_balance_escalates_to_radial():
    # O escalar fica pronto com RMSE ~13 sob balanço de branco:
    # margem não aceita, o RMSE manda escalar.
    observed = ucr.degrade(um.simulate_by_transform(*BLEND_SRGB),
                           gains=(1.15, 1.0, 0.82))
    result = use.classify_by_transform_cascade(observed)
    assert result["accepted_stage"] == "radial"
    history = result["stage_history"]
    assert [r["stage"] for r in history] == ["plain", "radial"]
    assert history[0]["accepted"] is False
    assert history[0]["reason"] in ("not_ready",
                                    "rmse_above_accept_gate")
    judged = uss._judge(BLEND_SRGB, result["classification"])
    assert "WRONG" not in judged.values()
    assert judged["alpha"] == "ok"


def test_gamma_gradient_wrong_ready_never_accepted_cheap():
    # Regressão medida 19/12/2026: gamma 0,5 + gradiente 0,4 deixa
    # plain e radial prontos com o alfa errado (RMSE 14,1/10,7).
    # A cascata tem de escalar e o estágio conjunto decide certo.
    observed = ujc.degrade_joint(
        um.simulate_by_transform(*BLEND_SRGB),
        gamma=0.5, gx=0.4, gy=0.2)
    result = use.classify_by_transform_cascade(observed)
    assert result["accepted_stage"] == "joint_local"
    history = result["stage_history"]
    assert [r["stage"] for r in history] == [
        "plain", "radial", "shadow", "wrinkle", "wrinkle_gamma",
        "shadow_gamma", "shadow_wrinkle", "shadow_wrinkle_gamma",
        "shadow_wrinkle_local", "shadow_wrinkle_local_gamma",
        "joint_local"]
    assert all(not r["accepted"] for r in history[:-1])
    assert result["gamma_estimate"] == pytest.approx(0.5, abs=0.1)
    judged = uss._judge(BLEND_SRGB, result["classification"])
    assert "WRONG" not in judged.values()
    assert judged["alpha"] == "ok"
    # O estágio barato pronto divergia do final: fica registrado.
    assert result["stage_disagreement"] is not None


def test_budget_limit_reports_escalation_pending():
    observed = ujc.degrade_joint(
        um.simulate_by_transform(*BLEND_SRGB),
        gamma=0.5, gx=0.4, gy=0.2)
    result = use.classify_by_transform_cascade(
        observed, max_stage="radial")
    assert result["accepted_stage"] is None
    assert result["escalation_pending"] is True
    assert [r["stage"] for r in result["stage_history"]] == [
        "plain", "radial"]


def test_evaluate_photo_clean_and_blocked_provenance():
    image = um.render_observed_image(*BLEND_SRGB, size=512)
    quad = perspective_sampling.QUADS["perspective_trapezoid"]
    photo = perspective_sampling._degrade(
        perspective_sampling._warp(image, quad), exposure=0.85,
        noise=3.0)
    session = use.evaluate_photo(photo, quad, PROVENANCE)
    assert session["verdict"] in ("ready_for_review", "inconclusive",
                                  "inconclusive_escalation_pending")
    assert session["native_ready"] is False
    assert session["classification"]["control_entry_untouched"] == 674
    blocked = use.evaluate_photo(photo, quad, {"source_kind": "x"},
                                 max_stage="plain")
    assert blocked["verdict"] == "blocked_provenance"
    assert blocked["provenance_problems"]


def test_wrinkle_photo_accepted_at_wrinkle_stage():
    # Dobra sem gamma resolve no resgate (~12 s), sem pagar os
    # minutos do estágio conjunto, que não modela a dobra.
    observed = uws.degrade_wrinkle(
        um.simulate_by_transform(*BLEND_SRGB), amplitude=0.2,
        freq=5.0, angle_deg=30.0, noise=2.0)
    result = use.classify_by_transform_cascade(observed)
    assert result["accepted_stage"] == "wrinkle"
    assert [r["stage"] for r in result["stage_history"]] == [
        "plain", "radial", "shadow", "wrinkle"]
    assert result["classification"]["wrinkle_rescue"][
        "accepted"] is True
    judged = uss._judge(BLEND_SRGB, result["classification"])
    assert "WRONG" not in judged.values()
    assert judged["alpha"] == "ok"
    assert result["escalation_pending"] is False


def test_gamma_photo_not_accepted_at_wrinkle_stage():
    # O resgate de dobra não modela gamma: gamma 0,5 + gradiente
    # (pronto-errado no radial) tem de recusar no estágio wrinkle
    # e deixar a escalação pendente quando o orçamento para nele.
    observed = ujc.degrade_joint(
        um.simulate_by_transform(*BLEND_SRGB),
        gamma=0.5, gx=0.4, gy=0.2)
    result = use.classify_by_transform_cascade(
        observed, max_stage="wrinkle")
    assert result["accepted_stage"] is None
    assert result["escalation_pending"] is True
    history = result["stage_history"]
    assert [r["stage"] for r in history] == [
        "plain", "radial", "shadow", "wrinkle"]
    assert history[-1]["accepted"] is False


def test_wrinkle_gamma_photo_accepted_at_wrinkle_gamma_stage():
    # Dobra+gamma recusa no resgate sem gamma e o conjunto
    # (joint_local) não modela a dobra: o estágio conjunto
    # dobra+gamma resolve, com gamma estimado perto do verdade.
    observed = ug.apply_gamma(
        uws.degrade_wrinkle(
            um.simulate_by_transform(*BLEND_SRGB), amplitude=0.2,
            freq=5.0, angle_deg=30.0, noise=2.0), 0.65)
    result = use.classify_by_transform_cascade(observed)
    assert result["accepted_stage"] == "wrinkle_gamma"
    assert [r["stage"] for r in result["stage_history"]] == [
        "plain", "radial", "shadow", "wrinkle", "wrinkle_gamma"]
    assert result["classification"]["wrinkle_gamma_rescue"][
        "accepted"] is True
    assert result["gamma_estimate"] == pytest.approx(0.65, abs=0.1)
    judged = uss._judge(BLEND_SRGB, result["classification"])
    assert "WRONG" not in judged.values()
    assert judged["alpha"] == "ok"
    assert result["escalation_pending"] is False


def test_gamma_gradient_not_accepted_at_wrinkle_gamma_stage():
    # Sem dobra, a triagem conjunta não pode inventar resgate:
    # gamma 0,5 + gradiente recusa no estágio wrinkle_gamma e a
    # escalação fica pendente quando o orçamento para nele.
    observed = ujc.degrade_joint(
        um.simulate_by_transform(*BLEND_SRGB),
        gamma=0.5, gx=0.4, gy=0.2)
    result = use.classify_by_transform_cascade(
        observed, max_stage="wrinkle_gamma")
    assert result["accepted_stage"] is None
    assert result["escalation_pending"] is True
    history = result["stage_history"]
    assert [r["stage"] for r in history] == [
        "plain", "radial", "shadow", "wrinkle", "wrinkle_gamma"]
    assert history[-1]["accepted"] is False


def test_shadow_photo_accepted_at_shadow_stage():
    # Borda de sombra 0,5 resolve no resgate (~14 s), sem pagar
    # os resgates de dobra nem os minutos do conjunto, que não
    # modelam o degrau de iluminação.
    observed = use2.degrade_shadow(
        um.simulate_by_transform(*BLEND_SRGB), depth=0.5,
        angle_deg=45.0, offset=0.1, softness=0.01, noise=2.0)
    result = use.classify_by_transform_cascade(observed)
    assert result["accepted_stage"] == "shadow"
    assert [r["stage"] for r in result["stage_history"]] == [
        "plain", "radial", "shadow"]
    assert result["classification"]["shadow_rescue"][
        "accepted"] is True
    judged = uss._judge(BLEND_SRGB, result["classification"])
    assert "WRONG" not in judged.values()
    assert judged["alpha"] == "ok"
    assert result["escalation_pending"] is False


def test_gamma_photo_not_accepted_at_shadow_stage():
    # O resgate de sombra não modela gamma: gamma 0,5 +
    # gradiente (pronto-errado no radial) tem de recusar no
    # estágio shadow e deixar a escalação pendente quando o
    # orçamento para nele.
    observed = ujc.degrade_joint(
        um.simulate_by_transform(*BLEND_SRGB),
        gamma=0.5, gx=0.4, gy=0.2)
    result = use.classify_by_transform_cascade(
        observed, max_stage="shadow")
    assert result["accepted_stage"] is None
    assert result["escalation_pending"] is True
    history = result["stage_history"]
    assert [r["stage"] for r in history] == [
        "plain", "radial", "shadow"]
    assert history[-1]["accepted"] is False


def test_shadow_gamma_photo_accepted_at_shadow_gamma_stage():
    # Sombra+gamma recusa no resgate simples e o conjunto
    # (joint_local) não modela o degrau: o estágio conjunto
    # sombra+gamma resolve, com gamma estimado perto do verdade.
    # Fica após dobra+gamma pelo custo da triagem (~110 s).
    observed = ug.apply_gamma(
        use2.degrade_shadow(
            um.simulate_by_transform(*BLEND_SRGB), depth=0.5,
            angle_deg=45.0, offset=0.1, softness=0.01,
            noise=2.0), 0.65)
    result = use.classify_by_transform_cascade(observed)
    assert result["accepted_stage"] == "shadow_gamma"
    assert [r["stage"] for r in result["stage_history"]] == [
        "plain", "radial", "shadow", "wrinkle", "wrinkle_gamma",
        "shadow_gamma"]
    assert result["classification"]["shadow_gamma_rescue"][
        "accepted"] is True
    assert result["gamma_estimate"] == pytest.approx(0.65, abs=0.1)
    judged = uss._judge(BLEND_SRGB, result["classification"])
    assert "WRONG" not in judged.values()
    assert judged["alpha"] == "ok"
    assert result["escalation_pending"] is False


def test_gamma_gradient_not_accepted_at_shadow_gamma_stage():
    # Sem sombra, a triagem conjunta não pode inventar resgate:
    # gamma 0,5 + gradiente recusa no estágio shadow_gamma (o
    # finalista pronto tem profundidade ~0) e a escalação fica
    # pendente quando o orçamento para nele.
    observed = ujc.degrade_joint(
        um.simulate_by_transform(*BLEND_SRGB),
        gamma=0.5, gx=0.4, gy=0.2)
    result = use.classify_by_transform_cascade(
        observed, max_stage="shadow_gamma")
    assert result["accepted_stage"] is None
    assert result["escalation_pending"] is True
    history = result["stage_history"]
    assert [r["stage"] for r in history] == [
        "plain", "radial", "shadow", "wrinkle", "wrinkle_gamma",
        "shadow_gamma"]
    assert history[-1]["accepted"] is False


def test_shadow_wrinkle_photo_accepted_at_shadow_wrinkle_stage():
    # Sombra+dobra recusa em cada resgate isolado e nos conjuntos
    # com gamma; o estágio conjunto sombra+dobra resolve, com os
    # dois portões de termo ao mesmo tempo.
    observed = usw2.degrade_shadow_wrinkle(
        um.simulate_by_transform(*BLEND_SRGB), noise=2.0)
    result = use.classify_by_transform_cascade(
        observed, max_stage="shadow_wrinkle")
    assert result["accepted_stage"] == "shadow_wrinkle"
    assert [r["stage"] for r in result["stage_history"]] == [
        "plain", "radial", "shadow", "wrinkle", "wrinkle_gamma",
        "shadow_gamma", "shadow_wrinkle"]
    assert result["classification"]["shadow_wrinkle_rescue"][
        "accepted"] is True
    judged = uss._judge(BLEND_SRGB, result["classification"])
    assert "WRONG" not in judged.values()
    assert judged["alpha"] == "ok"
    assert result["escalation_pending"] is False


def test_shadow_wrinkle_gamma_photo_accepted_at_its_stage():
    # Sombra+dobra+gamma 0,65 recusa nos isolados, nos conjuntos
    # com gamma de um termo e no sombra+dobra sem gamma; o
    # estágio sombra+dobra+gamma varre gamma sobre os finalistas
    # recusados e aceita na corrigida.
    observed = ug.apply_gamma(
        usw2.degrade_shadow_wrinkle(
            um.simulate_by_transform(*BLEND_SRGB), noise=2.0), 0.65)
    result = use.classify_by_transform_cascade(
        observed, max_stage="shadow_wrinkle_gamma")
    assert result["accepted_stage"] == "shadow_wrinkle_gamma"
    assert [r["stage"] for r in result["stage_history"]] == [
        "plain", "radial", "shadow", "wrinkle", "wrinkle_gamma",
        "shadow_gamma", "shadow_wrinkle", "shadow_wrinkle_gamma"]
    assert result["classification"][
        "shadow_wrinkle_gamma_rescue"]["accepted"] is True
    assert result["gamma_estimate"] == pytest.approx(0.65, abs=0.1)
    judged = uss._judge(BLEND_SRGB, result["classification"])
    assert "WRONG" not in judged.values()
    assert judged["alpha"] == "ok"
    assert result["escalation_pending"] is False


def test_shadow_wrinkle_local_photo_accepted_at_triple_stage():
    # Sombra+dobra+brilho amp 40 barra no portão de evidência do
    # sombra+dobra e o score penalizado/margem ficam abaixo do
    # portão genérico: a cascata aceita só pelo portão triplo,
    # sem marcar o alfa resolvido.
    observed = uswloc.degrade_shadow_wrinkle_local(
        um.simulate_by_transform(*BLEND_SRGB), amp=40.0)
    result = use.classify_by_transform_cascade(
        observed, max_stage="shadow_wrinkle_local")
    assert result["accepted_stage"] == "shadow_wrinkle_local"
    assert [r["stage"] for r in result["stage_history"]] == [
        "plain", "radial", "shadow", "wrinkle", "wrinkle_gamma",
        "shadow_gamma", "shadow_wrinkle", "shadow_wrinkle_gamma",
        "shadow_wrinkle_local"]
    assert all(not r["accepted"]
               for r in result["stage_history"][:-1])
    assert result["stage_history"][-1]["ready"] is True
    verdict = result["classification"]
    assert verdict["shadow_wrinkle_local_rescue"][
        "accepted"] is True
    assert verdict["dimensions"]["alpha"]["resolved"] is False
    judged = uss._judge(BLEND_SRGB, verdict)
    assert "WRONG" not in judged.values()
    # Melhor alfa é o verdadeiro, mas segue não resolvido pelo
    # portão genérico: quem aceita é o portão triplo.
    assert verdict["best"]["alpha"] == "alpha_blend_srgb"
    assert judged["alpha"] == "unresolved"
    assert result["escalation_pending"] is False


def test_shadow_wrinkle_local_gamma_photo_accepted_at_quad_stage():
    # Sombra+dobra+brilho amp 40 + gamma 0,65: o triplo recusa
    # e o quádruplo varre gamma sobre os finalistas dele,
    # aceitando na corrigida pelo portão triplo, sem marcar o
    # alfa resolvido.
    observed = ug.apply_gamma(
        uswloc.degrade_shadow_wrinkle_local(
            um.simulate_by_transform(*BLEND_SRGB), amp=40.0), 0.65)
    result = use.classify_by_transform_cascade(
        observed, max_stage="shadow_wrinkle_local_gamma")
    assert result["accepted_stage"] == "shadow_wrinkle_local_gamma"
    assert [r["stage"] for r in result["stage_history"]] == [
        "plain", "radial", "shadow", "wrinkle", "wrinkle_gamma",
        "shadow_gamma", "shadow_wrinkle", "shadow_wrinkle_gamma",
        "shadow_wrinkle_local", "shadow_wrinkle_local_gamma"]
    assert all(not r["accepted"]
               for r in result["stage_history"][:-1])
    assert result["stage_history"][-1]["ready"] is True
    verdict = result["classification"]
    assert verdict["shadow_wrinkle_local_gamma_rescue"][
        "accepted"] is True
    assert verdict["dimensions"]["alpha"]["resolved"] is False
    assert verdict["best"]["alpha"] == "alpha_blend_srgb"
    assert result["gamma_estimate"] == pytest.approx(0.65, abs=0.15)
    judged = uss._judge(BLEND_SRGB, verdict)
    assert "WRONG" not in judged.values()
    assert result["escalation_pending"] is False


def test_gamma_gradient_not_accepted_at_quad_stage():
    # Negativo do quádruplo: sem sombra/dobra/brilho, a varredura
    # de gamma sobre os finalistas do triplo não pode inventar
    # resgate; gamma 0,5 + gradiente recusa no estágio
    # shadow_wrinkle_local_gamma e a escalação fica pendente
    # quando o orçamento para nele (o conjunto decide depois,
    # coberto pelo teste de cascata completa).
    observed = ujc.degrade_joint(
        um.simulate_by_transform(*BLEND_SRGB),
        gamma=0.5, gx=0.4, gy=0.2)
    result = use.classify_by_transform_cascade(
        observed, max_stage="shadow_wrinkle_local_gamma")
    assert result["accepted_stage"] is None
    assert result["escalation_pending"] is True
    history = result["stage_history"]
    assert [r["stage"] for r in history] == [
        "plain", "radial", "shadow", "wrinkle", "wrinkle_gamma",
        "shadow_gamma", "shadow_wrinkle", "shadow_wrinkle_gamma",
        "shadow_wrinkle_local", "shadow_wrinkle_local_gamma"]
    assert all(not r["accepted"] for r in history)
    # A classificação final é a do estágio recusado (pode estar
    # errada, é por isso que escala): o que importa é o portão
    # quádruplo não aceitar.
    assert result["classification"][
        "shadow_wrinkle_local_gamma_rescue"]["accepted"] is False


def test_gamma_local_light_not_accepted_at_quad_stage():
    # Negativo do quádruplo: gamma 0,65 + brilho local amp 80
    # (sem sombra/dobra) é caso do conjunto joint_local; a
    # varredura do quádruplo não pode aceitá-lo inventando
    # sombra+dobra, e a escalação fica pendente no orçamento.
    observed = ujl.degrade_joint_local(
        um.simulate_by_transform(*BLEND_SRGB), gamma=0.65,
        amp=80.0, center=(0.3, -0.2), sigma=0.18)
    result = use.classify_by_transform_cascade(
        observed, max_stage="shadow_wrinkle_local_gamma")
    assert result["accepted_stage"] is None
    assert result["escalation_pending"] is True
    history = result["stage_history"]
    assert [r["stage"] for r in history] == [
        "plain", "radial", "shadow", "wrinkle", "wrinkle_gamma",
        "shadow_gamma", "shadow_wrinkle", "shadow_wrinkle_gamma",
        "shadow_wrinkle_local", "shadow_wrinkle_local_gamma"]
    assert all(not r["accepted"] for r in history)
    # A classificação final é a do estágio recusado (pode estar
    # errada, é por isso que escala): o que importa é o portão
    # quádruplo não aceitar.
    assert result["classification"][
        "shadow_wrinkle_local_gamma_rescue"]["accepted"] is False


def test_time_budget_stops_before_expensive_stage():
    # Negativo caro (22/12/2026): sem orçamento, foto que escala
    # paga triagens de minutos recusando. Com time_budget_s,
    # nenhum estágio novo começa após estourar; o primeiro
    # sempre roda e a escalação fica pendente, nunca pronta.
    observed = ucr.degrade(um.simulate_by_transform(*BLEND_SRGB),
                           gains=(1.15, 1.0, 0.82))
    ticks = iter([0.0, 0.0, 1.0, 100.0, 100.0])
    result = use.classify_by_transform_cascade(
        observed, time_budget_s=10.0,
        _clock=lambda: next(ticks))
    assert [r["stage"] for r in result["stage_history"]] == ["plain"]
    assert result["stage_history"][0]["elapsed_s"] == 1.0
    assert result["accepted_stage"] is None
    assert result["budget_exceeded"] is True
    assert result["skipped_stages"][0] == "radial"
    assert result["skipped_stages"][-1] == "joint_local"
    assert result["escalation_pending"] is True
    assert result["elapsed_s"] == 100.0
    assert result["native_ready"] is False
    assert result["control_entry_untouched"] == 674


def test_time_budget_generous_and_invalid():
    result = use.classify_by_transform_cascade(
        um.simulate_by_transform(*BLEND_SRGB),
        time_budget_s=3600.0)
    assert result["accepted_stage"] == "plain"
    assert result["budget_exceeded"] is False
    assert result["skipped_stages"] == []
    assert result["stage_history"][0]["elapsed_s"] >= 0.0
    with pytest.raises(use.UnifiedSessionError):
        use.classify_by_transform_cascade(
            um.simulate_by_transform(*BLEND_SRGB),
            time_budget_s=-1.0)
    # Infinito passava no >= 0 e virava orçamento sem limite
    # registrado no resultado; sem limite é None (23/12/2026).
    for bad in (float("inf"), float("nan")):
        with pytest.raises(use.UnifiedSessionError):
            use.classify_by_transform_cascade(
                um.simulate_by_transform(*BLEND_SRGB),
                time_budget_s=bad)


def test_photo_class_suggested_budgets():
    # Orçamentos crescem com a classe e cobrem os custos medidos;
    # classe desconhecida é erro, não orçamento silencioso.
    budgets = [use.suggested_time_budget_s(c) for c in
               ("limpa", "termo_unico", "gamma_composto",
                "combinada", "desconhecida")]
    assert budgets == sorted(budgets)
    assert budgets[0] >= 15.0 and budgets[-1] >= 900.0
    with pytest.raises(use.UnifiedSessionError):
        use.suggested_time_budget_s("inexistente")
    # Nome da classe em time_budget_s resolve p/ o sugerido e
    # fica registrado no resultado.
    result = use.classify_by_transform_cascade(
        um.simulate_by_transform(*BLEND_SRGB),
        time_budget_s="limpa")
    assert result["accepted_stage"] == "plain"
    assert result["photo_class"] == "limpa"
    assert result["time_budget_s"] == budgets[0]
    assert result["budget_exceeded"] is False
    assert result["control_entry_untouched"] == 674
    with pytest.raises(use.UnifiedSessionError):
        use.classify_by_transform_cascade(
            um.simulate_by_transform(*BLEND_SRGB),
            time_budget_s=True)


def test_photo_class_budget_audit_real_scenarios():
    # Aplica a classe sugerida no arnês: limpa (limpo e balanço de
    # branco) tem de caber nos 15 s da própria classe, aceitando
    # sem pular estágio.
    clean = use.classify_by_transform_cascade(
        um.simulate_by_transform(*BLEND_SRGB),
        time_budget_s="limpa")
    balance = use.classify_by_transform_cascade(
        ucr.degrade(um.simulate_by_transform(*BLEND_SRGB),
                    gains=(1.15, 1.0, 0.82)),
        time_budget_s="limpa")
    audit = use.audit_photo_class_budgets([
        ("limpo", "limpa", clean),
        ("balanco_branco", "limpa", balance),
    ])
    assert audit["all_within_class"] is True
    assert audit["violations"] == []
    assert [r["accepted_stage"] for r in audit["scenarios"]] == [
        "plain", "radial"]
    assert all(not r["budget_exceeded"]
               for r in audit["scenarios"])
    assert audit["tightest"]["headroom_s"] > 0
    assert audit["native_ready"] is False


def test_photo_class_budget_audit_flags_overrun():
    # Estágio em curso pode passar do orçamento (ele só barra
    # começar estágio novo): a auditoria marca over_budget sem
    # confundir com budget_exceeded, e rejeita classe trocada.
    over = {"elapsed_s": 700.0, "photo_class": "combinada",
            "time_budget_s": 600.0,
            "budget_exceeded": False, "accepted_stage": "wrinkle",
            "escalation_pending": False}
    audit = use.audit_photo_class_budgets(
        [("caro", "combinada", over)])
    assert audit["all_within_class"] is False
    assert audit["violations"][0]["headroom_s"] == -100.0
    assert audit["violations"][0]["budget_exceeded"] is False
    # Cobertura explícita: auditar uma classe não valida as outras.
    assert audit["classes_covered"] == ["combinada"]
    assert audit["classes_missing"] == [
        "limpa", "termo_unico", "gamma_composto", "desconhecida"]
    empty = use.audit_photo_class_budgets([])
    assert empty["classes_covered"] == []
    assert len(empty["classes_missing"]) == 5
    with pytest.raises(use.UnifiedSessionError):
        use.audit_photo_class_budgets([("trocado", "limpa", over)])
    with pytest.raises(use.UnifiedSessionError):
        use.audit_photo_class_budgets(
            [("sem_tempo", "limpa", {"photo_class": "limpa"})])
    assert use.audit_photo_class_budgets([])["tightest"] is None
    # elapsed negativo/NaN/infinito não é medição: sem a guarda,
    # negativo e NaN passavam como "dentro da classe" (22/12/2026).
    for bad in (-5.0, float("nan"), float("inf")):
        with pytest.raises(use.UnifiedSessionError):
            use.audit_photo_class_budgets(
                [("inválido", "limpa",
                  {"elapsed_s": bad, "photo_class": "limpa"})])
    # Rótulo da classe sem o orçamento dela não é medição da
    # classe: rodado com orçamento maior, nenhum estágio foi
    # pulado como a classe pularia (23/12/2026).
    for forged in (
            {"elapsed_s": 10.0, "photo_class": "limpa"},
            {"elapsed_s": 10.0, "photo_class": "limpa",
             "time_budget_s": 3600.0},
            {"elapsed_s": 10.0, "photo_class": "limpa",
             "time_budget_s": float("inf")},
            {"elapsed_s": 10.0, "photo_class": "limpa",
             "time_budget_s": 15.0, "budget_exceeded": "false"}):
        with pytest.raises(use.UnifiedSessionError):
            use.audit_photo_class_budgets(
                [("forjado", "limpa", forged)])


def test_photo_class_budget_audit_rejects_inconsistent():
    # Proveniência não basta (23/12/2026): resultado contraditório
    # — orçamento estourado em 1 s, aceito no estágio final, sem
    # escalação — passava como medição dentro da classe, embora a
    # cascata nunca produza essa combinação.
    base = {"elapsed_s": 1.0, "photo_class": "limpa",
            "time_budget_s": 15.0}
    inconsistent = (
        dict(base, budget_exceeded=True, escalation_pending=False,
             accepted_stage="joint_local", skipped_stages=[]),
        # Estourou sem estágio pulado / sem escalação / aceitando.
        dict(base, elapsed_s=20.0, budget_exceeded=True,
             escalation_pending=True, skipped_stages=[]),
        dict(base, elapsed_s=20.0, budget_exceeded=True,
             escalation_pending=False, skipped_stages=["radial"]),
        dict(base, elapsed_s=20.0, budget_exceeded=True,
             escalation_pending=True, skipped_stages=["radial"],
             accepted_stage="plain"),
        # Pulou estágio sem estourar; estágio fora da cascata.
        dict(base, budget_exceeded=False,
             skipped_stages=["radial"]),
        dict(base, accepted_stage="inexistente"),
        dict(base, accepted_stage="plain",
             escalation_pending=True),
        # Histórico que não é prefixo, soma acima do total ou
        # aceita sem accepted_stage (e vice-versa).
        dict(base, stage_history=[{"stage": "radial",
                                   "elapsed_s": 0.5}]),
        dict(base, stage_history=[{"stage": "plain",
                                   "elapsed_s": 50.0}]),
        dict(base, stage_history=[{"stage": "plain",
                                   "accepted": True,
                                   "elapsed_s": 0.5}]),
        dict(base, accepted_stage="radial",
             stage_history=[{"stage": "plain", "accepted": True,
                             "elapsed_s": 0.5}]),
    )
    for forged in inconsistent:
        with pytest.raises(use.UnifiedSessionError):
            use.audit_photo_class_budgets(
                [("inconsistente", "limpa", forged)])
    # Nome repetido contaria a mesma medição duas vezes.
    ok = dict(base, accepted_stage="plain",
              escalation_pending=False, budget_exceeded=False,
              skipped_stages=[],
              stage_history=[{"stage": "plain", "accepted": True,
                              "elapsed_s": 0.5}])
    with pytest.raises(use.UnifiedSessionError):
        use.audit_photo_class_budgets(
            [("dup", "limpa", ok), ("dup", "limpa", ok)])
    # Combinação que a cascata produz segue auditável: estourou
    # com estágio pulado e escalação, sem aceitar.
    audit = use.audit_photo_class_budgets([(
        "estourado", "limpa",
        dict(base, elapsed_s=20.0, budget_exceeded=True,
             escalation_pending=True, accepted_stage=None,
             skipped_stages=list(use.STAGES[1:]),
             stage_history=[{"stage": "plain", "accepted": False,
                             "elapsed_s": 20.0}]))])
    assert audit["all_within_class"] is False
    assert audit["scenarios"][0]["budget_exceeded"] is True
    assert use.audit_photo_class_budgets(
        [("ok", "limpa", ok)])["all_within_class"] is True
    # Cascata truncada por max_stage sem aceitar não mediu a
    # classe (23/12/2026): plain+radial recusando em 3 s passava
    # como "limpa dentro da classe" sem tentar os estágios
    # caros. O resultado agora registra max_stage e a auditoria
    # recusa a medição truncada; aceitando, o custo é completo.
    truncated = use.classify_by_transform_cascade(
        use2.degrade_shadow(
            um.simulate_by_transform(*BLEND_SRGB), depth=0.5,
            angle_deg=45.0, offset=0.1, softness=0.01, noise=2.0),
        max_stage="radial", time_budget_s="limpa")
    assert truncated["max_stage"] == "radial"
    assert truncated["accepted_stage"] is None
    assert truncated["escalation_pending"] is True
    with pytest.raises(use.UnifiedSessionError):
        use.audit_photo_class_budgets(
            [("truncado", "limpa", truncated)])
    accepted_truncated = dict(ok, max_stage="plain")
    assert use.audit_photo_class_budgets(
        [("ok_truncado", "limpa",
          accepted_truncated)])["all_within_class"] is True
    # Escalação pendente sem estouro na cascata completa, aceite
    # antes do fim do histórico e pulados desalinhados do
    # histórico também são combinações impossíveis.
    for forged in (
            dict(base, max_stage="joint_local",
                 escalation_pending=True, budget_exceeded=False,
                 accepted_stage=None),
            dict(base, max_stage="inexistente"),
            dict(base, accepted_stage="radial",
                 escalation_pending=False,
                 stage_history=[
                     {"stage": "plain", "accepted": True,
                      "elapsed_s": 0.4},
                     {"stage": "radial", "accepted": True,
                      "elapsed_s": 0.4}]),
            dict(base, elapsed_s=20.0, budget_exceeded=True,
                 escalation_pending=True, accepted_stage=None,
                 skipped_stages=["shadow", "wrinkle"],
                 stage_history=[{"stage": "plain",
                                 "accepted": False,
                                 "elapsed_s": 20.0}])):
        with pytest.raises(use.UnifiedSessionError):
            use.audit_photo_class_budgets(
                [("inconsistente2", "limpa", forged)])
    # Pulado tem de ser o sufixo final dos permitidos e aceite/
    # histórico não passam do max_stage (23/12/2026): pulado
    # parcial deixava estágio nem rodado nem pulado, e histórico
    # curto sem aceite nem estouro media só parte da cascata.
    for forged in (
            dict(base, elapsed_s=20.0, budget_exceeded=True,
                 escalation_pending=True, accepted_stage=None,
                 max_stage="joint_local",
                 skipped_stages=["radial", "shadow"]),
            dict(base, elapsed_s=20.0, budget_exceeded=True,
                 escalation_pending=True, accepted_stage=None,
                 skipped_stages=list(use.STAGES)),
            dict(base, max_stage="plain",
                 accepted_stage="radial",
                 escalation_pending=False),
            dict(base, max_stage="plain",
                 accepted_stage="plain",
                 escalation_pending=False,
                 stage_history=[
                     {"stage": "plain", "accepted": False,
                      "elapsed_s": 0.4},
                     {"stage": "radial", "accepted": True,
                      "elapsed_s": 0.4}]),
            dict(base, accepted_stage=None,
                 escalation_pending=False, budget_exceeded=False,
                 skipped_stages=[],
                 stage_history=[{"stage": "plain",
                                 "accepted": False,
                                 "elapsed_s": 0.5}]),
            dict(base, accepted_stage=None,
                 escalation_pending=False, budget_exceeded=False,
                 skipped_stages=[], stage_history=[])):
        with pytest.raises(use.UnifiedSessionError):
            use.audit_photo_class_budgets(
                [("inconsistente3", "limpa", forged)])


def test_photo_class_budget_audit_escalation_and_history_fields():
    # Escalação pendente sem estouro e sem max_stage passava
    # (23/12/2026): ou é impossível na cascata completa ou é
    # truncamento sem aceite, que não mediu a classe. Histórico
    # sem elapsed_s/accepted por registro e estágio começando
    # já no orçamento (teria sido pulado) também passavam.
    base = {"elapsed_s": 1.0, "photo_class": "limpa",
            "time_budget_s": 15.0}
    for forged in (
            dict(base, escalation_pending=True,
                 budget_exceeded=False, accepted_stage=None),
            dict(base, accepted_stage="plain",
                 escalation_pending=False,
                 stage_history=[{"stage": "plain",
                                 "accepted": True}]),
            dict(base, accepted_stage="plain",
                 escalation_pending=False,
                 stage_history=[{"stage": "plain",
                                 "elapsed_s": 0.5}]),
            dict(base, elapsed_s=21.0, accepted_stage="radial",
                 escalation_pending=False, budget_exceeded=False,
                 skipped_stages=[],
                 stage_history=[
                     {"stage": "plain", "accepted": False,
                      "elapsed_s": 20.0},
                     {"stage": "radial", "accepted": True,
                      "elapsed_s": 1.0}])):
        with pytest.raises(use.UnifiedSessionError):
            use.audit_photo_class_budgets(
                [("inconsistente4", "limpa", forged)])
    # Estourado sem escalation_pending registrado: a linha
    # deriva a escalação do estouro, não reporta False.
    audit = use.audit_photo_class_budgets([(
        "estourado_sem_flag", "limpa",
        dict(base, elapsed_s=20.0, budget_exceeded=True,
             accepted_stage=None,
             skipped_stages=list(use.STAGES[1:]),
             stage_history=[{"stage": "plain", "accepted": False,
                             "elapsed_s": 20.0}]))])
    assert audit["scenarios"][0]["escalation_pending"] is True
    assert audit["all_within_class"] is False


@pytest.mark.slow
def test_photo_class_budget_audit_expensive_classes():
    # Classes caras com cenários reais (22/12/2026): termo único
    # (sombra 0,5; dobra) tem de caber nos 90 s e dobra+gamma
    # 0,65 nos 300 s da classe gamma_composto, aceitando no
    # estágio esperado sem pular estágio nem pronto-errado.
    shadow = use.classify_by_transform_cascade(
        use2.degrade_shadow(
            um.simulate_by_transform(*BLEND_SRGB), depth=0.5,
            angle_deg=45.0, offset=0.1, softness=0.01, noise=2.0),
        time_budget_s="termo_unico")
    wrinkle = use.classify_by_transform_cascade(
        uws.degrade_wrinkle(
            um.simulate_by_transform(*BLEND_SRGB), amplitude=0.2,
            freq=5.0, angle_deg=30.0, noise=2.0),
        time_budget_s="termo_unico")
    wrinkle_gamma = use.classify_by_transform_cascade(
        ug.apply_gamma(
            uws.degrade_wrinkle(
                um.simulate_by_transform(*BLEND_SRGB),
                amplitude=0.2, freq=5.0, angle_deg=30.0,
                noise=2.0), 0.65),
        time_budget_s="gamma_composto")
    audit = use.audit_photo_class_budgets([
        ("sombra", "termo_unico", shadow),
        ("dobra", "termo_unico", wrinkle),
        ("dobra_gamma", "gamma_composto", wrinkle_gamma),
    ])
    assert audit["all_within_class"] is True
    assert audit["violations"] == []
    assert [r["accepted_stage"] for r in audit["scenarios"]] == [
        "shadow", "wrinkle", "wrinkle_gamma"]
    assert all(not r["budget_exceeded"]
               and r["headroom_s"] > 0
               for r in audit["scenarios"])
    for result in (shadow, wrinkle, wrinkle_gamma):
        judged = uss._judge(BLEND_SRGB, result["classification"])
        assert "WRONG" not in judged.values()
        assert result["control_entry_untouched"] == 674
    assert audit["native_ready"] is False


def test_expensive_budget_audit_is_marked_slow():
    # Execução seletiva (22/12/2026): a auditoria das classes
    # caras leva minutos e fica fora da suíte rápida com
    # `-m "not slow"`; `-m slow` roda só ela. O marcador é
    # registrado em pytest.ini (--strict-markers barra typo).
    marks = {m.name for m in
             test_photo_class_budget_audit_expensive_classes.pytestmark}
    assert "slow" in marks
