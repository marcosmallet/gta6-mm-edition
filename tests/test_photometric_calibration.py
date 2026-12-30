"""Testes da calibração fotométrica dos patches (fixtures sintéticas)."""

import pytest

from backend import channel_observation, observation_session, uv_orientation
from backend import photometric_calibration as pc

DIRECT = channel_observation.predictions()["slot4_direct_rgb"]


def distort(patches, gains, offset, exposure=1.0):
    return {
        name: [min(255.0, max(0.0, exposure * gains[i] * c + offset))
               for i, c in enumerate(rgb)]
        for name, rgb in patches.items()
    }


def test_identity_calibration_recovers_patches():
    observed = distort(DIRECT, (1.0, 1.0, 1.0), 10.0, 0.85)
    result = pc.calibrate(observed)
    assert result["verdict"] == "calibrated"
    assert result["gray128_residual"] < 1.0
    for name, rgb in DIRECT.items():
        for got, want in zip(result["patches"][name], rgb, strict=True):
            assert got == pytest.approx(want, abs=0.1)
    assert result["erases_tint_signature"] is True
    assert result["native_ready"] is False
    assert result["control_entry_untouched"] == 674


def test_strong_distortion_raw_incompatible_calibrated_family():
    observed = distort(DIRECT, (1.25, 1.0, 0.70), 25.0, 0.7)
    result = pc.evaluate(observed)
    assert result["raw"]["verdict"] == "incompatible"
    assert result["calibration"]["verdict"] == "calibrated"
    # Direto x tint seguem inseparáveis: nunca classificar um deles.
    assert result["calibrated"]["verdict"] == "ambiguous"
    assert set(result["calibrated"]["candidates"]) <= {
        "slot4_direct_rgb",
        "color_tint_multiply_argb",
        "color_tint_multiply_abgr",
    }
    assert result["calibrated"]["scores"][0]["rmse"] < 1.0


@pytest.mark.parametrize(
    "hypothesis",
    ["grayscale_luma", "perm_bgr", "red_mask_tinted"],
)
def test_calibration_recovers_other_families(hypothesis):
    predicted = channel_observation.predictions()[hypothesis]
    observed = distort(predicted, (1.12, 1.0, 0.82), 14.0, 0.78)
    result = pc.evaluate(observed)
    assert result["calibrated"]["verdict"] == "classified"
    assert result["calibrated"]["hypothesis"] == hypothesis
    assert result["calibrated"]["scores"][0]["rmse"] < 3.0


def test_clipped_white_refused():
    observed = distort(DIRECT, (1.0, 1.0, 1.0), 0.0, 1.2)
    result = pc.calibrate(observed)
    assert result["verdict"] == "calibration_unreliable"
    assert result["patches"] is None
    assert any("clipado" in p for p in result["problems"])


def test_crushed_black_refused():
    observed = distort(DIRECT, (1.0, 1.0, 1.0), 0.0, 0.8)
    result = pc.calibrate(observed)
    assert result["verdict"] == "calibration_unreliable"
    assert any("esmagado" in p for p in result["problems"])


def test_low_dynamic_range_refused():
    observed = distort(DIRECT, (1.0, 1.0, 1.0), 100.0, 0.15)
    result = pc.calibrate(observed)
    assert result["verdict"] == "calibration_unreliable"
    assert any("faixa dinâmica" in p for p in result["problems"])


def test_gamma_nonlinearity_refused():
    observed = {
        name: [10.0 + 200.0 * (c / 255.0) ** 1.8 for c in rgb]
        for name, rgb in DIRECT.items()
    }
    result = pc.calibrate(observed)
    assert result["verdict"] == "calibration_unreliable"
    assert result["gray128_residual"] > pc.MAX_GRAY_RESIDUAL
    assert any("gray128" in p for p in result["problems"])


def test_invalid_observation_rejected():
    with pytest.raises(pc.PhotometricCalibrationError):
        pc.calibrate({"red": [255, 0, 0]})
    bad = {name: list(rgb) for name, rgb in DIRECT.items()}
    bad["red"] = [300, 0, 0]
    with pytest.raises(pc.PhotometricCalibrationError):
        pc.calibrate(bad)


def test_sweep_shows_calibration_gain():
    sweep = pc.synthetic_distortion_sweep()["distortions"]
    strong = sweep["forte"]["slot4_direct_rgb"]
    assert strong["raw_verdict"] == "incompatible"
    assert strong["calibrated_rmse"] < 1.0
    for label in sweep.values():
        for row in label.values():
            assert row["calibrated_rmse"] <= row["raw_rmse"]


def _provenance():
    return {
        "source_kind": "synthetic_local",
        "variant": "white",
        "entry": 1019,
        "control_untouched": True,
        "synthetic_art": True,
        "recorded_by": "test_photometric_calibration",
        "recorded_at": "local",
    }


def test_session_with_calibration_ready_for_review():
    corners = {c: list(rgb) for c, rgb in
               uv_orientation.expected_corners("identity").items()}
    observed = distort(DIRECT, (1.25, 1.0, 0.70), 25.0, 0.7)
    raw_session = observation_session.evaluate(
        corners, observed, _provenance())
    assert raw_session["verdict"] == "incompatible"
    assert raw_session["calibration"] is None
    calibrated_session = observation_session.evaluate(
        corners, observed, _provenance(), calibrate_patches=True)
    assert calibrated_session["calibration"]["verdict"] == "calibrated"
    assert calibrated_session["verdict"] == "ready_for_review"
    assert calibrated_session["channel_family_ambiguity"] is True
    assert calibrated_session["native_ready"] is False


def test_session_calibration_refusal_falls_back_to_raw():
    corners = {c: list(rgb) for c, rgb in
               uv_orientation.expected_corners("identity").items()}
    observed = distort(DIRECT, (1.0, 1.0, 1.0), 0.0, 1.2)  # clipado
    session = observation_session.evaluate(
        corners, observed, _provenance(), calibrate_patches=True)
    assert session["calibration"]["verdict"] == "calibration_unreliable"
    assert session["channel"] == channel_observation.classify(observed)
