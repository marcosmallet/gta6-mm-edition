"""Testes da robustez de captura do marcador unificado (ganho/offset)."""

import pytest
from PIL import Image

from backend import perspective_sampling
from backend import unified_capture_robustness as ucr
from backend import unified_marker as um

PROVENANCE = {
    "source_kind": "synthetic_local",
    "variant": "white",
    "entry": 1019,
    "control_untouched": True,
    "synthetic_art": True,
    "recorded_by": "test_unified_capture_robustness",
    "recorded_at": "local",
}
WB = {"gains": (1.15, 1.0, 0.82)}


def _classify(truth, **kwargs):
    observed = ucr.degrade(um.simulate_by_transform(*truth), **kwargs)
    return ucr.classify_by_transform(observed)


@pytest.mark.parametrize("truth", ucr.HARNESS_CASES)
@pytest.mark.parametrize("scenario", list(ucr.HARNESS_SCENARIOS.values()),
                         ids=list(ucr.HARNESS_SCENARIOS))
def test_harness_transform_alpha_resolved(truth, scenario):
    verdict = _classify(truth, **scenario)
    assert verdict["verdict"] != "incompatible"
    assert verdict["dimensions"]["transform"]["resolved"]
    assert verdict["best"]["transform"] == truth[0]
    assert verdict["dimensions"]["alpha"]["resolved"]
    assert verdict["best"]["alpha"] == truth[2]
    family = next((f for f in ucr.CHANNEL_FAMILIES.values()
                   if truth[1] in f), frozenset())
    assert (verdict["best"]["channel"] == truth[1]
            or (verdict["channel_family_ambiguity"]
                and verdict["best"]["channel"] in family))
    assert verdict["native_ready"] is False
    assert verdict["control_entry_untouched"] == 674
    assert verdict["combinations_scored"] == 560


def test_white_balance_recovers_gains():
    verdict = _classify(("rot90_cw", "perm_grb", "alpha_blend_srgb"), **WB)
    assert verdict["verdict"] == "classified"
    # sombreamento 0,8 da simulação × ganhos da captura
    assert verdict["fit"]["gains"] == pytest.approx([0.92, 0.8, 0.656],
                                                    abs=0.01)
    assert verdict["fit"]["fit_valid"] is True


def test_direct_tint_family_ambiguous_under_white_balance():
    verdict = _classify(("identity", "slot4_direct_rgb",
                         "alpha_blend_srgb"), **WB)
    assert verdict["verdict"] == "ambiguous"
    assert verdict["channel_family"] == "direct_tint"
    assert verdict["dimensions"]["transform"]["resolved"]
    assert verdict["dimensions"]["alpha"]["resolved"]


def test_mono_family_ambiguous_under_free_gains():
    verdict = _classify(("rot180", "grayscale_luma",
                         "alpha_inverted_blend"))
    assert verdict["verdict"] == "ambiguous"
    assert verdict["channel_family"] == "mono"
    assert {c["channel"] for c in verdict["candidates"]} <= ucr.MONO_FAMILY


def test_scalar_classifier_fails_strong_white_balance():
    truth = ("identity", "slot4_direct_rgb", "alpha_blend_srgb")
    observed = ucr.degrade(um.simulate_by_transform(*truth),
                           gains=(1.3, 0.9, 0.7))
    assert um.classify_by_transform(observed)["verdict"] == "incompatible"
    robust = ucr.classify_by_transform(observed)
    assert robust["dimensions"]["transform"]["resolved"]
    assert robust["dimensions"]["alpha"]["resolved"]


def test_uniform_background_refused():
    observed = um.simulate_by_transform(
        "identity", "slot4_direct_rgb", "alpha_blend_srgb")
    flat = {t: {g: {name: [30.0, 30.0, 30.0] for name in patches}
                for g, patches in obs.items()}
            for t, obs in observed.items()}
    assert ucr.classify_by_transform(flat)["verdict"] == "incompatible"


def test_implausible_fit_is_penalized():
    rmse, fit = ucr._score(0.0, [0.6, -0.5, 0.5], [0.0, 0.0, 0.0],
                           [200.0, 200.0, 200.0])
    assert fit["fit_valid"] is False
    assert rmse >= ucr.INVALID_FIT_PENALTY


def test_photo_session_ready_under_white_balance():
    image = um.render_observed_image(
        "identity", "slot4_direct_rgb", "alpha_blend_srgb", size=512)
    quad = perspective_sampling.QUADS["perspective_trapezoid"]
    photo = perspective_sampling._warp(image, quad)
    pixels = photo.load()
    for y in range(photo.height):
        for x in range(photo.width):
            r, g, b = pixels[x, y]
            pixels[x, y] = (min(255, round(r * 1.15)), g,
                            round(b * 0.82))
    session = ucr.evaluate_photo(photo, quad, PROVENANCE)
    assert session["verdict"] == "ready_for_review"
    assert session["classification"]["channel_family"] == "direct_tint"


def test_photo_session_blocked_without_provenance():
    image = Image.new("RGB", (640, 640), (30, 30, 30))
    quad = perspective_sampling.QUADS["inset_aligned"]
    session = ucr.evaluate_photo(image, quad, {})
    assert session["verdict"] == "blocked_provenance"


def test_invalid_observation_rejected():
    with pytest.raises(ucr.UnifiedCaptureError):
        ucr.classify_by_transform({"identity": {}})
