"""Testes do resgate conjunto sombra+dobra do marcador unificado.

Subconjunto deliberado do arnês (docs/UNIFIED_SHADOW_WRINKLE.md):
sombra+dobra derruba o radial e cada resgate isolado; o conjunto
recupera (inclusive fora da grade), não aceita foto só com um
dos termos e, com gamma junto, varre gamma sobre os finalistas
recusados e aceita na observação corrigida.
"""

import pytest

from backend import unified_gamma as ug
from backend import unified_marker as um
from backend import unified_shadow_edge as use
from backend import unified_shadow_wrinkle as usw2
from backend import unified_spatial_shading as uss
from backend import unified_wrinkle_shading as uws

IDENTITY = ("identity", "slot4_direct_rgb", "alpha_blend_srgb")
ROT90 = ("rot90_cw", "perm_grb", "alpha_blend_linear")


def test_shadow_plus_wrinkle_breaks_radial_and_joint_recovers():
    observed = usw2.degrade_shadow_wrinkle(
        um.simulate_by_transform(*IDENTITY), noise=2.0)
    plain = uss.classify_by_transform(observed, radial=True)
    assert not usw2._ready(plain)
    assert plain["best"]["rmse"] > 10
    verdict = usw2.classify_by_transform_shadow_wrinkle(
        observed, plain=plain)
    judged = uss._judge(IDENTITY, verdict)
    assert verdict["shadow_wrinkle_rescue"]["accepted"] is True
    assert usw2._ready(verdict)
    assert judged["transform"] == "ok"
    assert judged["alpha"] == "ok"
    assert judged["channel"] in ("ok", "family-ok")
    assert verdict["fit"]["shadow_a"] == pytest.approx(-0.5,
                                                       abs=0.1)
    assert verdict["fit"]["wrinkle_amplitude"] == pytest.approx(
        0.2, abs=0.05)
    assert verdict["native_ready"] is False
    assert verdict["control_entry_untouched"] == 674


def test_joint_rescue_recovers_off_grid_case():
    observed = usw2.degrade_shadow_wrinkle(
        um.simulate_by_transform(*ROT90), depth=0.4,
        shadow_angle_deg=38.0, offset=0.07, softness=0.02,
        amplitude=0.18, freq=4.7, wrinkle_angle_deg=52.0,
        noise=2.0)
    verdict = usw2.classify_by_transform_shadow_wrinkle(observed)
    judged = uss._judge(ROT90, verdict)
    assert verdict["shadow_wrinkle_rescue"]["accepted"] is True
    assert usw2._ready(verdict)
    assert judged["transform"] == "ok"
    assert judged["alpha"] == "ok"
    assert "WRONG" not in judged.values()


def test_wrinkle_only_not_accepted_by_joint_rescue():
    # Só dobra: a grade de dobra sozinha já explica (bacia);
    # o portão de dois termos barra o conjunto.
    observed = uws.degrade_wrinkle(
        um.simulate_by_transform(*IDENTITY), amplitude=0.2,
        freq=5.0, angle_deg=30.0, noise=2.0)
    verdict = usw2.classify_by_transform_shadow_wrinkle(observed)
    rescue = verdict["shadow_wrinkle_rescue"]
    assert rescue["attempted"] is False
    assert rescue["reason"] == "two_term_evidence_missing"
    assert "WRONG" not in uss._judge(IDENTITY, verdict).values()


def test_shadow_only_not_accepted_by_joint_rescue():
    # Só sombra: a grade de sombra sozinha já explica (bacia).
    observed = use.degrade_shadow(
        um.simulate_by_transform(*IDENTITY), depth=0.5,
        angle_deg=45.0, offset=0.1, softness=0.01, noise=2.0)
    verdict = usw2.classify_by_transform_shadow_wrinkle(observed)
    rescue = verdict["shadow_wrinkle_rescue"]
    assert rescue["attempted"] is False
    assert rescue["reason"] == "two_term_evidence_missing"
    assert "WRONG" not in uss._judge(IDENTITY, verdict).values()


def test_gamma_gradient_not_accepted_by_joint_rescue():
    # Gamma+gradiente sem sombra/dobra: o portão de evidência
    # dos dois termos barra a triagem alternada (312 s recusando
    # sem ele, medido) e nada é inventado.
    observed = ug.apply_gamma(
        use.degrade_shadow(um.simulate_by_transform(*IDENTITY),
                           gx=0.4, gy=-0.3, noise=2.0), 0.65)
    verdict = usw2.classify_by_transform_shadow_wrinkle(observed)
    rescue = verdict["shadow_wrinkle_rescue"]
    assert rescue["attempted"] is False
    assert rescue["reason"] == "two_term_evidence_missing"
    assert rescue["evidence"]["shadow_ratio"] > 0.90
    assert "WRONG" not in uss._judge(IDENTITY, verdict).values()


def test_clean_observation_skips_rescue():
    observed = um.simulate_by_transform(*IDENTITY)
    verdict = usw2.classify_by_transform_shadow_wrinkle(observed)
    assert verdict["shadow_wrinkle_rescue"] == {
        "attempted": False, "reason": "plain_ready"}
    assert usw2._ready(verdict)


def test_shadow_wrinkle_gamma_recovers_via_finalist_scan():
    # Sombra+dobra+gamma 0,65: o resgate sem gamma recusa com
    # finalistas perto da verdade (RMSE de triagem 9,43); a
    # varredura de gamma sobre eles acha gamma≈0,67 e a
    # corrigida aceita nos portões do resgate + score ≤5.
    observed = ug.apply_gamma(
        usw2.degrade_shadow_wrinkle(
            um.simulate_by_transform(*IDENTITY), noise=2.0), 0.65)
    verdict = usw2.classify_by_transform_shadow_wrinkle_gamma(
        observed)
    rescue = verdict["shadow_wrinkle_gamma_rescue"]
    assert rescue["accepted"] is True
    assert rescue["score"] <= 5.0
    assert verdict["gamma_estimate"] == pytest.approx(0.65,
                                                      abs=0.1)
    assert usw2._ready(verdict)
    judged = uss._judge(IDENTITY, verdict)
    assert judged["transform"] == "ok"
    assert judged["alpha"] == "ok"
    assert "WRONG" not in judged.values()
    assert verdict["native_ready"] is False
    assert verdict["control_entry_untouched"] == 674


def test_gamma_gradient_skips_shadow_wrinkle_gamma_scan():
    # Sem sombra/dobra o portão de evidência barra antes da
    # triagem alternada: sem finalistas, sem varredura de gamma
    # e sem marcador inventado.
    observed = ug.apply_gamma(
        use.degrade_shadow(um.simulate_by_transform(*IDENTITY),
                           gx=0.4, gy=-0.3, noise=2.0), 0.65)
    verdict = usw2.classify_by_transform_shadow_wrinkle_gamma(
        observed)
    rescue = verdict["shadow_wrinkle_gamma_rescue"]
    assert rescue["attempted"] is False
    assert rescue["reason"] == "two_term_evidence_missing"
    assert "WRONG" not in uss._judge(IDENTITY, verdict).values()


def test_shadow_wrinkle_gamma_above_one_recovers():
    # Sombra+dobra+gamma 1,3: o radial escolhe alfa errado
    # (premultiplied vs. blend_srgb) e a varredura presa ao
    # alfa do plain recusava sem prometer bacia (score 12,288).
    # Varrendo também o alfa, a corrigida aceita nos mesmos
    # portões, sem afrouxar nenhum.
    observed = ug.apply_gamma(
        usw2.degrade_shadow_wrinkle(
            um.simulate_by_transform(*IDENTITY), noise=2.0), 1.3)
    verdict = usw2.classify_by_transform_shadow_wrinkle_gamma(
        observed)
    rescue = verdict["shadow_wrinkle_gamma_rescue"]
    assert rescue["accepted"] is True
    assert rescue["alpha_screen"] == "alpha_blend_srgb"
    assert rescue["score"] <= 5.0
    assert verdict["gamma_estimate"] == pytest.approx(1.3,
                                                      abs=0.15)
    assert usw2._ready(verdict)
    judged = uss._judge(IDENTITY, verdict)
    assert judged["transform"] == "ok"
    assert judged["alpha"] == "ok"
    assert "WRONG" not in judged.values()
    assert verdict["native_ready"] is False
    assert verdict["control_entry_untouched"] == 674


def test_shadow_wrinkle_gamma_above_one_other_truth():
    # Gamma 1,3 nas outras verdades do arnês (medido 22/12):
    # rot90/perm_grb/blend_linear aceita em 382 s (gamma 1,284,
    # RMSE 3,696, score 4,196) e flip/grayscale/alpha_ignored
    # idem em 151 s — esta última vira teste pelo custo; a
    # varredura de alfa acha alpha_ignored, não o alfa do plain.
    truth = ("flip_top_bottom", "grayscale_luma", "alpha_ignored")
    observed = ug.apply_gamma(
        usw2.degrade_shadow_wrinkle(
            um.simulate_by_transform(*truth), noise=2.0), 1.3)
    verdict = usw2.classify_by_transform_shadow_wrinkle_gamma(
        observed)
    rescue = verdict["shadow_wrinkle_gamma_rescue"]
    assert rescue["accepted"] is True
    assert rescue["alpha_screen"] == "alpha_ignored"
    assert rescue["score"] <= 5.0
    assert verdict["gamma_estimate"] == pytest.approx(1.3,
                                                      abs=0.15)
    assert usw2._ready(verdict)
    judged = uss._judge(truth, verdict)
    assert judged == {"transform": "ok", "channel": "ok",
                      "alpha": "ok"}
    assert verdict["native_ready"] is False
    assert verdict["control_entry_untouched"] == 674
