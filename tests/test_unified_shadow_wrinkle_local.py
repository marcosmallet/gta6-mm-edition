"""Testes do resgate triplo sombra+dobra+brilho local.

Sombra+dobra+brilho amp 40 derruba o radial e barra no portão
de evidência do resgate sombra+dobra; o oráculo triplo tem
RMSE bruto ~3,2 mas score penalizado ~6,1 e margem de alfa
~5,6, abaixo do portão genérico de um termo. O resgate triplo
aceita pelo portão próprio de três termos (RMSE bruto ≤4,
margem de alfa ≥4,5, três termos significativos) sem marcar
o alfa resolvido, e recusa os controles negativos medidos:
sombra+dobra sem brilho (termo local espúrio) e
gamma+gradiente (RMSE bruto alto, alfa errado).
"""

from backend import unified_gamma as ug
from backend import unified_marker as um
from backend import unified_shadow_edge as use
from backend import unified_shadow_wrinkle as usw
from backend import unified_shadow_wrinkle_local as usw3
from backend import unified_spatial_shading as uss

IDENTITY = ("identity", "slot4_direct_rgb", "alpha_blend_srgb")


def test_shadow_wrinkle_local_amp40_accepts_own_gate():
    observed = usw3.degrade_shadow_wrinkle_local(
        um.simulate_by_transform(*IDENTITY), amp=40.0)
    verdict = usw3.classify_by_transform_shadow_wrinkle_local(
        observed)
    rescue = verdict["shadow_wrinkle_local_rescue"]
    assert rescue["accepted"] is True
    assert verdict["best"]["transform"] == "identity"
    assert verdict["best"]["alpha"] == "alpha_blend_srgb"
    assert verdict["fit"]["raw_rmse"] <= usw3.MAX_RAW_RMSE
    assert verdict["dimensions"]["alpha"]["margin"] \
        >= usw3.MIN_ALPHA_MARGIN
    # O portão genérico segue não resolvendo o alfa: quem
    # aceita é o portão triplo, registrado no veredito.
    assert verdict["dimensions"]["alpha"]["resolved"] is False
    judged = uss._judge(IDENTITY, verdict)
    assert judged["transform"] == "ok"
    assert judged["channel"] == "family-ok"
    assert "WRONG" not in judged.values()
    assert verdict["native_ready"] is False
    assert verdict["control_entry_untouched"] == 674


def test_shadow_wrinkle_without_local_rejects():
    # Sem brilho local o termo espúrio fica abaixo do portão
    # de significância (amp 2,41 medido): sem marcador
    # inventado, vale o veredito radial.
    observed = usw.degrade_shadow_wrinkle(
        um.simulate_by_transform(*IDENTITY), noise=2.0)
    verdict = usw3.classify_by_transform_shadow_wrinkle_local(
        observed)
    rescue = verdict["shadow_wrinkle_local_rescue"]
    assert rescue["accepted"] is False
    checks = rescue["finalists"][0]["gate"]["checks"]
    assert checks["local_significant"] is False
    assert "WRONG" not in uss._judge(IDENTITY, verdict).values()


def test_shadow_wrinkle_local_gamma_accepts():
    # Quatro termos: sombra+dobra+brilho amp 40 + gamma 0,65.
    # O triplo recusa (RMSE bruto 5,459, margem de alfa 2,702);
    # a varredura de gamma sobre os finalistas (com alfa) acha
    # gamma 0,7408 com score 7,021 — acima da bacia 6,5 do
    # sombra+dobra+gamma, dentro da bacia própria 7,5 — e a
    # corrigida aceita no portão triplo, alfa não resolvido.
    observed = ug.apply_gamma(
        usw3.degrade_shadow_wrinkle_local(
            um.simulate_by_transform(*IDENTITY), amp=40.0), 0.65)
    verdict = usw3.classify_by_transform_shadow_wrinkle_local_gamma(
        observed)
    rescue = verdict["shadow_wrinkle_local_gamma_rescue"]
    assert rescue["accepted"] is True
    assert rescue["alpha_screen"] == "alpha_blend_srgb"
    assert 0.6 < verdict["gamma_estimate"] < 0.85
    assert verdict["best"]["transform"] == "identity"
    assert verdict["best"]["alpha"] == "alpha_blend_srgb"
    assert verdict["fit"]["raw_rmse"] <= usw3.MAX_RAW_RMSE
    assert verdict["dimensions"]["alpha"]["resolved"] is False
    assert "WRONG" not in uss._judge(IDENTITY, verdict).values()
    assert verdict["native_ready"] is False
    assert verdict["control_entry_untouched"] == 674


def test_gamma_gradient_rejects_triple_gate():
    # Gamma+gradiente não tem os três termos: o finalista fica
    # com RMSE bruto acima do portão e alfa errado, e recusa.
    observed = ug.apply_gamma(
        use.degrade_shadow(um.simulate_by_transform(*IDENTITY),
                           gx=0.4, gy=-0.3, noise=2.0), 0.65)
    verdict = usw3.classify_by_transform_shadow_wrinkle_local(
        observed)
    rescue = verdict["shadow_wrinkle_local_rescue"]
    assert rescue["accepted"] is False
    checks = rescue["finalists"][0]["gate"]["checks"]
    assert checks["raw_rmse"] is False
    assert "WRONG" not in uss._judge(IDENTITY, verdict).values()
