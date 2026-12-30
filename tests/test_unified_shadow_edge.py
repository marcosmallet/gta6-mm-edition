"""Testes da borda de sombra do marcador unificado.

Subconjunto deliberado do arnês (docs/UNIFIED_SHADOW_EDGE.md):
cada resgate leva segundos; a suíte cobre o degrau que derruba
o espacial+radial, a recuperação, o controle negativo sem
sombra (gamma+gradiente) e a validação da degradação.
"""

import pytest

from backend import unified_gamma as ug
from backend import unified_marker as um
from backend import unified_shadow_edge as use
from backend import unified_spatial_shading as uss

IDENTITY = ("identity", "slot4_direct_rgb", "alpha_blend_srgb")
ROT90 = ("rot90_cw", "perm_grb", "alpha_blend_linear")


def test_shadow_step_breaks_radial_and_rescue_recovers():
    observed = use.degrade_shadow(
        um.simulate_by_transform(*IDENTITY), depth=0.5,
        angle_deg=0.0, noise=2.0)
    plain = uss.classify_by_transform(observed, radial=True)
    assert not use._ready(plain)
    assert plain["best"]["rmse"] > 10
    verdict = use.classify_by_transform_shadow(observed)
    assert verdict["shadow_rescue"]["accepted"] is True
    assert use._ready(verdict)
    assert verdict["best"]["transform"] == "identity"
    assert verdict["best"]["alpha"] == "alpha_blend_srgb"
    assert verdict["fit"]["shadow_a"] == pytest.approx(-0.43, abs=0.1)
    assert verdict["native_ready"] is False


def test_shadow_rescue_recovers_rot90_blend_linear():
    observed = use.degrade_shadow(
        um.simulate_by_transform(*ROT90), depth=0.5,
        angle_deg=45.0, offset=0.1, softness=0.01, noise=2.0)
    verdict = use.classify_by_transform_shadow(observed)
    assert verdict["shadow_rescue"]["accepted"] is True
    assert use._ready(verdict)
    assert verdict["best"]["transform"] == "rot90_cw"
    assert verdict["best"]["alpha"] == "alpha_blend_linear"
    assert verdict["fit"]["shadow_edge"][0] == pytest.approx(
        45.0, abs=15.0)


def test_shadow_rescue_does_not_accept_wrinkle():
    from backend import unified_wrinkle_shading as uw

    observed = uw.degrade_wrinkle(
        um.simulate_by_transform(*IDENTITY), amplitude=0.2,
        freq=5.0, angle_deg=30.0, noise=2.0)
    verdict = use.classify_by_transform_shadow(observed)
    assert verdict["shadow_rescue"]["accepted"] is False
    assert not use._ready(verdict)


def test_clean_observation_skips_rescue():
    observed = use.degrade_shadow(
        um.simulate_by_transform(*ROT90), noise=2.0)
    verdict = use.classify_by_transform_shadow(observed)
    assert verdict["shadow_rescue"] == {"attempted": False,
                                        "reason": "plain_ready"}
    assert use._ready(verdict)


def test_degrade_shadow_validates_inputs():
    simulated = um.simulate_by_transform(*IDENTITY)
    with pytest.raises(use.UnifiedShadowEdgeError):
        use.degrade_shadow(simulated, depth=0.95)
    with pytest.raises(use.UnifiedShadowEdgeError):
        use.degrade_shadow(simulated, softness=0.001)
    with pytest.raises(use.UnifiedShadowEdgeError):
        use.degrade_shadow({"identity": {}}, depth=0.5)


def test_shadow_gamma_rescue_recovers_joint_case():
    # Sombra+gamma recusava no resgate sem gamma (RMSE ~18);
    # a triagem conjunta (gamma, θ, offset, suavidade) recupera.
    observed = ug.apply_gamma(
        use.degrade_shadow(um.simulate_by_transform(*IDENTITY),
                           depth=0.5, angle_deg=45.0, offset=0.1,
                           softness=0.01, noise=2.0),
        0.65)
    verdict = use.classify_by_transform_shadow_gamma(observed)
    judged = uss._judge(IDENTITY, verdict)
    assert judged["transform"] == "ok"
    assert judged["alpha"] == "ok"
    assert judged["channel"] in ("ok", "family-ok")
    assert verdict["shadow_rescue"]["accepted"] is False
    assert verdict["shadow_gamma_rescue"]["accepted"] is True
    assert verdict["gamma_estimate"] == pytest.approx(0.65,
                                                      abs=0.05)
    assert verdict["fit"]["shadow_a"] == pytest.approx(-0.5,
                                                       abs=0.1)
    assert verdict["native_ready"] is False
    assert verdict["control_entry_untouched"] == 674


def test_gamma_without_shadow_not_accepted_by_joint_rescue():
    # Gamma+gradiente sem sombra: o resgate conjunto não pode
    # aceitar inventando borda; escala sem pronto-errado.
    observed = ug.apply_gamma(
        use.degrade_shadow(um.simulate_by_transform(*IDENTITY),
                           gx=0.4, gy=-0.3, noise=2.0),
        0.65)
    verdict = use.classify_by_transform_shadow_gamma(observed)
    assert verdict["shadow_gamma_rescue"]["accepted"] is False
    assert "WRONG" not in uss._judge(IDENTITY, verdict).values()
