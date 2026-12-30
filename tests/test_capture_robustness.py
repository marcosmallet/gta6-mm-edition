"""Testes da robustez de captura do marcador de orientação (sintético)."""

import pytest

from backend import capture_robustness as cr
from backend import channel_observation, observation_session, uv_orientation


def scaled_corners(transform, factor):
    return {c: [round(v * factor) for v in rgb]
            for c, rgb in uv_orientation.expected_corners(transform).items()}


def test_transformed_image_matches_expected_corners():
    for transform in uv_orientation.TRANSFORMS:
        image = cr.transformed_image(transform)
        assert uv_orientation.sample_corners(image) == \
            uv_orientation.expected_corners(transform)


@pytest.mark.parametrize("factor", [0.55, 0.5, 0.35])
def test_raw_refuses_darkened_capture_chroma_recovers(factor):
    for transform in uv_orientation.TRANSFORMS:
        corners = scaled_corners(transform, factor)
        assert uv_orientation.classify(corners)["verdict"] == \
            "incompatible"
        result = cr.classify_chromaticity(corners)
        assert result["verdict"] == "classified"
        assert result["transform"] == transform
        assert result["mode"] == "chromaticity"
        assert result["native_ready"] is False


def test_chroma_invariant_to_gamma():
    corners = {c: [255 * (v / 255) ** 2.2 for v in rgb]
               for c, rgb in
               uv_orientation.expected_corners("transpose").items()}
    result = cr.classify_chromaticity(corners)
    assert result["verdict"] == "classified"
    assert result["transform"] == "transpose"


def test_monochrome_observation_is_refused_not_classified():
    # Hipótese monocromática: cantos viram cinzas de luminância.
    gray = {"tl": [76, 76, 76], "tr": [150, 150, 150],
            "br": [255, 255, 255], "bl": [29, 29, 29]}
    result = cr.classify_chromaticity(gray)
    assert result["verdict"] == "incompatible"
    assert result["transform"] is None


def test_too_dark_corner_is_refused():
    corners = scaled_corners("identity", 0.08)  # soma do vermelho ~20
    result = cr.classify_chromaticity(corners)
    assert result["verdict"] == "incompatible"
    assert result["darkest_corner_sum"] < cr.MIN_CORNER_SUM


def test_invalid_observation_rejected():
    with pytest.raises(cr.CaptureRobustnessError):
        cr.classify_chromaticity({"tl": [255, 0, 0]})
    with pytest.raises(cr.CaptureRobustnessError):
        cr.transformed_image("rot45")


def test_median_sampling_beats_single_pixel_under_noise():
    image = cr._noise(cr.transformed_image("identity"), 40.0, seed=3)
    expected = uv_orientation.expected_corners("identity")
    single = uv_orientation.sample_corners(image)
    median = cr.sample_corners_median(image)
    single_worst = max(uv_orientation._distance(single[c], expected[c])
                       for c in uv_orientation.CORNERS)
    median_worst = max(uv_orientation._distance(median[c], expected[c])
                       for c in uv_orientation.CORNERS)
    assert median_worst < single_worst
    assert median_worst < 15.0


def test_degradation_report_never_misclassifies():
    report = cr.degradation_report()
    assert report["native_ready"] is False
    assert report["control_entry_untouched"] == 674
    for tally in report["scenarios"].values():
        assert tally["raw_wrong"] == 0
        assert tally["chroma_wrong"] == 0
    exposure = report["scenarios"]["exposure_0.5"]
    assert exposure["raw_refused"] == 8
    assert exposure["chroma_correct"] == 8
    mono = report["scenarios"]["monochrome"]
    assert mono["chroma_refused"] == 8


def _provenance():
    return {
        "source_kind": "synthetic_local",
        "variant": "white",
        "entry": 1019,
        "control_untouched": True,
        "synthetic_art": True,
        "recorded_by": "tests",
        "recorded_at": "local",
    }


def test_session_fallback_is_opt_in_and_recorded():
    corners = scaled_corners("rot90_cw", 0.5)
    patches = {name: list(rgb) for name, rgb in
               channel_observation.predictions()[
                   "slot4_direct_rgb"].items()}
    without = observation_session.evaluate(corners, patches, _provenance())
    assert without["verdict"] == "incompatible"
    assert without["orientation_raw"] is None
    with_fallback = observation_session.evaluate(
        corners, patches, _provenance(), chromaticity_fallback=True)
    assert with_fallback["verdict"] == "ready_for_review"
    assert with_fallback["orientation"]["transform"] == "rot90_cw"
    assert with_fallback["orientation"]["mode"] == "chromaticity"
    assert with_fallback["orientation_raw"]["verdict"] == "incompatible"
    assert with_fallback["native_ready"] is False


def test_session_fallback_does_not_rescue_monochrome():
    gray = {"tl": [76, 76, 76], "tr": [150, 150, 150],
            "br": [255, 255, 255], "bl": [29, 29, 29]}
    patches = {name: list(rgb) for name, rgb in
               channel_observation.predictions()[
                   "slot4_direct_rgb"].items()}
    result = observation_session.evaluate(
        gray, patches, _provenance(), chromaticity_fallback=True)
    assert result["verdict"] == "incompatible"
    assert result["orientation_raw"] is None
