"""Testes da dobra de tecido do marcador unificado.

Subconjunto deliberado: o resgate tria 300 pares (f, θ) e roda a
classificação completa nos finalistas (~20 s por caso); o arnês
completo vive no relatório (docs/UNIFIED_WRINKLE.md).
"""

import math

import pytest

from backend import unified_gamma as ug
from backend import unified_marker as um
from backend import unified_spatial_shading as uss
from backend import unified_wrinkle_shading as uws

BLEND_SRGB = ("identity", "slot4_direct_rgb", "alpha_blend_srgb")
BLEND_LINEAR = ("rot90_cw", "perm_grb", "alpha_blend_linear")


def _observed(truth, **kwargs):
    return uws.degrade_wrinkle(um.simulate_by_transform(*truth),
                               **kwargs)


def test_wrinkle_basis_and_factor_composition():
    positions = [(0.0, 0.0), (0.25, 0.0), (-0.5, 0.5)]
    sins, coss = uss._wrinkle_basis(positions, 2.0, 0.0)
    assert sins[0] == pytest.approx(0.0)
    assert coss[0] == pytest.approx(1.0)
    assert sins[1] == pytest.approx(math.sin(math.pi))
    factors = uss._factors(positions, 0.0, 0.0,
                           wrinkle=(sins, coss),
                           wrinkle_a=0.2, wrinkle_b=0.0)
    assert factors[0] == pytest.approx(1.0)
    # Linearização exata no ponto atual (consistência do solve).
    composite = [[100.0, 150.0, 80.0]] * 3
    offsets = [0.0, 0.0, 0.0]
    current = [0.3, -0.2, 0.5, 0.0, 0.0, 0.0, 0.0, 0.15, -0.1]
    basis = uss._wrinkle_basis(positions, 3.0, 30.0)
    solved = uss._solve_gradient(composite, offsets,
                                 [[0.0, 0.0, 0.0]] * 3, positions,
                                 radial=True, current=current,
                                 wrinkle=basis)
    assert len(solved) == 10


def test_wrinkle_rescue_recovers_off_grid_case():
    observed = _observed(BLEND_SRGB, amplitude=0.2, freq=5.0,
                         angle_deg=30.0, noise=2.0)
    plain = uss.classify_by_transform(observed, radial=True)
    assert not uws._ready(plain)
    verdict = uws.classify_by_transform_wrinkle(observed)
    judged = uss._judge(BLEND_SRGB, verdict)
    assert judged["transform"] == "ok"
    assert judged["alpha"] == "ok"
    assert judged["channel"] in ("ok", "family-ok")
    assert verdict["wrinkle_rescue"]["accepted"] is True
    assert verdict["fit"]["wrinkle"] == [5.0, 30.0]
    assert verdict["fit"]["wrinkle_amplitude"] == pytest.approx(
        0.2, abs=0.03)
    assert verdict["native_ready"] is False
    assert verdict["control_entry_untouched"] == 674


def test_clean_capture_does_not_attempt_rescue():
    verdict = uws.classify_by_transform_wrinkle(_observed(BLEND_SRGB))
    assert verdict["wrinkle_rescue"]["attempted"] is False
    assert "WRONG" not in uss._judge(BLEND_SRGB, verdict).values()


def test_blend_linear_under_wrinkle():
    observed = _observed(BLEND_LINEAR, amplitude=0.2, freq=4.0,
                         angle_deg=45.0, noise=2.0)
    verdict = uws.classify_by_transform_wrinkle(observed)
    judged = uss._judge(BLEND_LINEAR, verdict)
    assert judged["transform"] == "ok"
    assert judged["alpha"] == "ok"
    assert "WRONG" not in judged.values()


def test_wrinkle_gamma_rescue_recovers_joint_case():
    # Dobra+gamma recusava no resgate sem gamma (ciclo 02:53);
    # a triagem conjunta (gamma, f, θ) recupera a leitura.
    observed = ug.apply_gamma(
        _observed(BLEND_SRGB, amplitude=0.2, freq=5.0,
                  angle_deg=30.0, noise=2.0),
        0.65)
    verdict = uws.classify_by_transform_wrinkle_gamma(observed)
    judged = uss._judge(BLEND_SRGB, verdict)
    assert judged["transform"] == "ok"
    assert judged["alpha"] == "ok"
    assert judged["channel"] in ("ok", "family-ok")
    assert verdict["wrinkle_rescue"]["accepted"] is False
    assert verdict["wrinkle_gamma_rescue"]["accepted"] is True
    assert verdict["gamma_estimate"] == pytest.approx(0.65,
                                                      abs=0.05)
    assert verdict["fit"]["wrinkle_amplitude"] == pytest.approx(
        0.2, abs=0.03)
    assert verdict["native_ready"] is False
    assert verdict["control_entry_untouched"] == 674


def test_gamma_without_wrinkle_not_accepted_by_joint_rescue():
    # Gamma+gradiente sem dobra: nenhum resgate de dobra pode
    # aceitar (amplitude/score barram); escala sem pronto-errado.
    observed = ug.apply_gamma(
        _observed(BLEND_SRGB, gx=0.4, gy=-0.3, noise=2.0), 0.65)
    verdict = uws.classify_by_transform_wrinkle_gamma(observed)
    assert verdict["wrinkle_gamma_rescue"]["accepted"] is False
    assert "WRONG" not in uss._judge(BLEND_SRGB, verdict).values()


def test_degrade_wrinkle_validation():
    with pytest.raises(uws.UnifiedWrinkleError):
        _observed(BLEND_SRGB, amplitude=0.9)
    with pytest.raises(uss.UnifiedSpatialError):
        uss.classify_by_transform(_observed(BLEND_SRGB),
                                  wrinkle=(99.0, 0.0))
