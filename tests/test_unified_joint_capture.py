"""Testes da captura conjunta gamma + gradiente do marcador unificado.

Subconjunto deliberado: cada classificação conjunta roda a grade de
gamma × 560 combinações espaciais (~25 s), então o arnês completo
vive no relatório (docs/UNIFIED_JOINT_CAPTURE.md), não na suíte.
"""

import pytest
from PIL import Image

from backend import perspective_sampling
from backend import unified_joint_capture as ujc
from backend import unified_marker as um
from backend import unified_spatial_shading as uss

PROVENANCE = {
    "source_kind": "synthetic_local",
    "variant": "white",
    "entry": 1019,
    "control_untouched": True,
    "synthetic_art": True,
    "recorded_by": "test_unified_joint_capture",
    "recorded_at": "local",
}
BLEND_SRGB = ("identity", "slot4_direct_rgb", "alpha_blend_srgb")
BLEND_LINEAR = ("rot90_cw", "perm_grb", "alpha_blend_linear")
PREMULTIPLIED = ("rot90_ccw", "perm_bgr", "alpha_premultiplied")


def _judged(case, result):
    return uss._judge(case, result["classification"])


def test_gamma_plus_gradient_no_longer_resolves_alpha_wrong():
    observed = ujc.degrade_joint(um.simulate_by_transform(*BLEND_SRGB),
                                 gamma=0.5, gx=0.4, gy=0.2)
    # Só espacial (gamma=1 assumido) resolve o alfa errado.
    spatial = uss.classify_by_transform(observed)
    assert spatial["dimensions"]["alpha"]["resolved"]
    assert spatial["dimensions"]["alpha"]["value"] == \
        "alpha_blend_linear"
    # Conjunto: gamma, gradiente e alfa voltam à verdade.
    result = ujc.classify_by_transform_joint(observed)
    assert result["gamma_estimate"] == pytest.approx(0.5, abs=0.03)
    judged = _judged(BLEND_SRGB, result)
    assert judged["transform"] == "ok"
    assert judged["alpha"] == "ok"
    assert judged["channel"] in ("ok", "family-ok")
    gx, gy = result["classification"]["fit"]["gradient"]
    assert gx == pytest.approx(0.4, abs=0.1)
    assert gy == pytest.approx(0.2, abs=0.1)
    assert result["gamma_margin_alpha"] is not None
    assert result["gamma_margin_alpha"] > 0
    assert result["native_ready"] is False
    assert result["control_entry_untouched"] == 674


def test_clean_capture_invents_neither_gamma_nor_gradient():
    result = ujc.classify_by_transform_joint(
        um.simulate_by_transform(*BLEND_SRGB))
    assert result["gamma_estimate"] == pytest.approx(1.0, abs=0.03)
    gx, gy = result["classification"]["fit"]["gradient"]
    assert abs(gx) < 0.05
    assert abs(gy) < 0.05
    assert "WRONG" not in _judged(BLEND_SRGB, result).values()


def test_gamma_above_one_with_gradient_recovers_blend_linear():
    observed = ujc.degrade_joint(um.simulate_by_transform(*BLEND_LINEAR),
                                 gamma=1.4, gx=0.4, gy=0.2)
    result = ujc.classify_by_transform_joint(observed)
    assert result["gamma_estimate"] == pytest.approx(1.4, abs=0.05)
    assert _judged(BLEND_LINEAR, result) == {
        "transform": "ok", "channel": "ok", "alpha": "ok"}


def test_saturation_gate_uses_original_observation():
    # Gradiente forte + balanço satura >10% dos valores originais;
    # a correção inversa de gamma os rebaixaria, mas o portão mede
    # a observação original e recusa resolver qualquer dimensão.
    observed = ujc.degrade_joint(
        um.simulate_by_transform(*PREMULTIPLIED),
        gamma=0.65, gx=0.8, gy=-0.5, gains=(1.3, 1.1, 0.82),
        offsets=(8.0, -4.0, 10.0), noise=3.0, seed=3)
    result = ujc.classify_by_transform_joint(observed)
    verdict = result["classification"]
    assert verdict["saturated_fraction_original"] > \
        uss.MAX_SATURATED_FRACTION
    assert verdict["saturation_gate"] is True
    assert not any(d["resolved"]
                   for d in verdict["dimensions"].values())
    assert "WRONG" not in _judged(PREMULTIPLIED, result).values()


def test_invalid_observation_raises():
    with pytest.raises(ujc.UnifiedJointError):
        ujc.classify_by_transform_joint({"identity": {}})
    with pytest.raises(ujc.UnifiedJointError):
        ujc.degrade_joint({}, gamma=0)


def test_photo_session_with_provenance():
    image = um.render_observed_image(*BLEND_SRGB, size=512)
    width, height = image.size
    gradient = Image.linear_gradient("L").resize((width, height))
    shaded = Image.composite(
        image, Image.new("RGB", image.size, (40, 40, 40)),
        gradient.point(lambda v: 120 + v // 2))
    gamma_table = [round(255 * (i / 255) ** 0.65) for i in range(256)]
    toned = shaded.point(gamma_table * 3)
    quad = perspective_sampling.QUADS["perspective_trapezoid"]
    photo = perspective_sampling._warp(toned, quad)
    session = ujc.evaluate_photo(photo, quad, PROVENANCE)
    assert session["verdict"] == "ready_for_review"
    assert session["gamma_estimate"] == pytest.approx(0.65, abs=0.15)
    assert session["native_ready"] is False
