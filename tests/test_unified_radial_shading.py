"""Testes do sombreamento radial do marcador unificado.

Subconjunto deliberado: cada classificação roda as 560 combinações
com alternância (~1–2 s; a conjunta com gamma, dezenas de
segundos), então o arnês completo vive no relatório
(docs/UNIFIED_RADIAL_SHADING.md), não na suíte.
"""

import pytest

from backend import unified_gamma as ug
from backend import unified_joint_capture as ujc
from backend import unified_marker as um
from backend import unified_radial_shading as urs
from backend import unified_spatial_shading as uss

BLEND_SRGB = ("identity", "slot4_direct_rgb", "alpha_blend_srgb")
BLEND_LINEAR = ("rot90_cw", "perm_grb", "alpha_blend_linear")
PREMULTIPLIED = ("rot90_ccw", "perm_bgr", "alpha_premultiplied")


def _observed(truth, **kwargs):
    return urs.degrade_radial(um.simulate_by_transform(*truth), **kwargs)


def test_radial_recovers_where_linear_refuses():
    observed = _observed(BLEND_SRGB, k=0.8)
    linear = uss.classify_by_transform(observed)
    assert not linear["dimensions"]["alpha"]["resolved"]
    verdict = urs.classify_by_transform_radial(observed)
    judged = uss._judge(BLEND_SRGB, verdict)
    assert judged["transform"] == "ok"
    assert judged["alpha"] == "ok"
    assert judged["channel"] in ("ok", "family-ok")
    assert verdict["fit"]["radial_k"] == pytest.approx(0.8, abs=0.05)
    assert verdict["combinations_scored"] == 560
    assert verdict["native_ready"] is False
    assert verdict["control_entry_untouched"] == 674


def test_clean_capture_does_not_invent_vignette():
    verdict = urs.classify_by_transform_radial(_observed(BLEND_SRGB))
    assert abs(verdict["fit"]["radial_k"]) < 0.05
    assert "WRONG" not in uss._judge(BLEND_SRGB, verdict).values()


def test_blend_linear_under_radial():
    verdict = urs.classify_by_transform_radial(
        _observed(BLEND_LINEAR, k=1.2))
    judged = uss._judge(BLEND_LINEAR, verdict)
    assert judged["transform"] == "ok"
    assert judged["alpha"] == "ok"
    assert verdict["fit"]["radial_k"] == pytest.approx(1.2, abs=0.05)


def test_radial_with_gradient_white_balance_and_noise():
    verdict = urs.classify_by_transform_radial(_observed(
        PREMULTIPLIED, k=0.8, gx=0.4, gy=-0.3,
        gains=(1.15, 1.0, 0.82), offsets=(8.0, -4.0, 10.0),
        noise=3.0, seed=3))
    judged = uss._judge(PREMULTIPLIED, verdict)
    assert judged["transform"] == "ok"
    assert judged["alpha"] == "ok"
    assert "WRONG" not in judged.values()
    assert verdict["fit"]["radial_k"] == pytest.approx(0.8, abs=0.1)


def test_degrade_radial_validates_input():
    with pytest.raises(urs.UnifiedRadialError):
        urs.degrade_radial({}, k=0.8)
    with pytest.raises(urs.UnifiedRadialError):
        urs.degrade_radial(um.simulate_by_transform(*BLEND_SRGB), k=3.0)


def test_joint_gamma_with_radial():
    # Ordem da captura: vinheta/gradiente na luz, gamma por último.
    observed = ug.apply_gamma(_observed(BLEND_SRGB, k=0.8), 0.65)
    result = ujc.classify_by_transform_joint(observed, radial=True)
    judged = uss._judge(BLEND_SRGB, result["classification"])
    assert judged["transform"] == "ok"
    assert judged["alpha"] == "ok"
    assert result["classification"]["fit"]["radial_k"] == \
        pytest.approx(0.8, abs=0.15)
