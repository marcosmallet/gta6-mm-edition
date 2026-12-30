"""Testes da luz local do marcador unificado (brilho/sombra).

Subconjunto deliberado: o resgate procura o centro do blob em grade
(~20 classificações de 560 combinações, dezenas de segundos), então
o arnês completo vive no relatório (docs/UNIFIED_LOCAL_LIGHT.md),
não na suíte.
"""

import pytest

from backend import unified_local_light as ull
from backend import unified_marker as um
from backend import unified_spatial_shading as uss

BLEND_SRGB = ("identity", "slot4_direct_rgb", "alpha_blend_srgb")
ALPHA_IGNORED = ("flip_left_right", "red_mask_tinted",
                 "alpha_ignored")


def _observed(truth, **kwargs):
    return ull.degrade_local(um.simulate_by_transform(*truth),
                             **kwargs)


def test_clean_capture_does_not_attempt_rescue():
    verdict = ull.classify_by_transform(_observed(BLEND_SRGB))
    assert verdict["local_light"]["attempted"] is False
    assert "WRONG" not in uss._judge(BLEND_SRGB, verdict).values()
    assert verdict["native_ready"] is False
    assert verdict["control_entry_untouched"] == 674


def test_specular_glare_rescued():
    observed = _observed(BLEND_SRGB, amp=40.0)
    radial = uss.classify_by_transform(observed, radial=True)
    assert not radial["dimensions"]["alpha"]["resolved"]
    verdict = ull.classify_by_transform(observed)
    assert verdict["local_light"]["accepted"] is True
    assert verdict["fit"]["local_amp"] >= ull.MIN_LOCAL_AMP
    judged = uss._judge(BLEND_SRGB, verdict)
    assert judged["transform"] == "ok"
    assert judged["alpha"] == "ok"
    assert "WRONG" not in judged.values()
    assert verdict["combinations_scored"] == 560


def test_local_shadow_rescued():
    observed = _observed(ALPHA_IGNORED, shadow=0.7,
                         center=(-0.25, 0.2), sigma=0.2)
    verdict = ull.classify_by_transform(observed)
    assert verdict["local_light"]["accepted"] is True
    assert verdict["fit"]["local_shadow"] == pytest.approx(
        0.7, abs=0.15)
    judged = uss._judge(ALPHA_IGNORED, verdict)
    assert judged["transform"] == "ok"
    assert "WRONG" not in judged.values()


def test_degrade_local_validates_input():
    with pytest.raises(ull.UnifiedLocalLightError):
        ull.degrade_local({}, amp=40.0)
    with pytest.raises(ull.UnifiedLocalLightError):
        ull.degrade_local(um.simulate_by_transform(*BLEND_SRGB),
                          shadow=1.5)


def test_local_center_and_exclude_validate():
    observed = _observed(BLEND_SRGB)
    with pytest.raises(uss.UnifiedSpatialError):
        uss.classify_by_transform(observed, radial=True,
                                  local_center=(2.0, 0.0))
    with pytest.raises(uss.UnifiedSpatialError):
        uss.classify_by_transform(observed, radial=True,
                                  exclude=(99,))
    with pytest.raises(uss.UnifiedSpatialError):
        uss.classify_by_transform(observed, radial=True,
                                  exclude=tuple(range(15)))


def test_local_fit_converges_with_joint_solve_and_relaxation():
    # Regressão 19/12/2026: s e A resolvidos em separado + alternância
    # simples paravam em RMSE bruto 3,86 (modelo exato em ~0) e margem
    # de alfa 2,41 sob sombra 0,7; com resolução conjunta e
    # sobre-relaxação o ajuste fecha e a margem quase dobra — ainda
    # abaixo do portão 6, recusa honesta sem WRONG.
    observed = _observed(BLEND_SRGB, shadow=0.7, center=(-0.25, 0.2),
                         sigma=0.2)
    verdict = uss.classify_by_transform(
        observed, radial=True, local_center=(-0.25, 0.2),
        local_sigma=0.2)
    assert verdict["fit"]["raw_rmse"] < 1.0
    assert verdict["fit"]["local_shadow"] == pytest.approx(0.7, abs=0.05)
    alpha = verdict["dimensions"]["alpha"]
    assert alpha["value"] == "alpha_blend_srgb"
    assert alpha["margin"] > 4.0
    assert "WRONG" not in uss._judge(BLEND_SRGB, verdict).values()
