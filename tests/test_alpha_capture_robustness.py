"""Testes da robustez de captura do marcador de alfa (sintético)."""

import pytest

from backend import alpha_capture_robustness as acr
from backend import alpha_observation as ao
from backend import observation_session


def _wb(observed, gains=(1.25, 1.0, 0.70)):
    return {name: [min(255.0, v * gains[c]) for c, v in enumerate(values)]
            for name, values in observed.items()}


@pytest.mark.parametrize("hypothesis", ao.HYPOTHESES)
def test_white_balance_breaks_raw_but_gain_recovers(hypothesis):
    observed = _wb(ao.simulate(hypothesis))
    raw = ao.classify(observed)
    assert raw["hypothesis"] != hypothesis  # via crua recusa sob WB
    gain = acr.classify_per_channel_gain(observed)
    assert gain["verdict"] == "classified"
    assert gain["hypothesis"] == hypothesis
    assert gain["margin"] >= 10
    assert gain["evidence"] == "D"
    assert gain["native_ready"] is False


@pytest.mark.parametrize("hypothesis", ao.HYPOTHESES)
def test_clean_and_exposure_still_classify(hypothesis):
    for scenario in ("clean", "exposure_0.5", "white_balance_exposure",
                     "noise_4"):
        observed = acr._degrade(ao.simulate(hypothesis), scenario)
        gain = acr.classify_per_channel_gain(observed)
        assert gain["verdict"] == "classified", (scenario, gain)
        assert gain["hypothesis"] == hypothesis


def test_gamma_shrinks_margin_to_refusal_not_wrong_answer():
    # Gamma não é corrigido: blend sRGB sob gamma 0,7 fica a <6 RMSE
    # do blend linear e deve recusar, nunca classificar errado.
    observed = acr._degrade(ao.simulate("alpha_blend_srgb"), "gamma_0.7")
    gain = acr.classify_per_channel_gain(observed)
    assert gain["verdict"] == "ambiguous"
    assert "alpha_blend_srgb" in gain["candidates"]


def test_degradation_report_never_wrong_and_wb_recovered():
    report = acr.degradation_report()
    for scenario, rows in report.items():
        for hypothesis, row in rows.items():
            if row["gain_verdict"] == "classified":
                assert row["gain_correct"], (scenario, hypothesis)
    assert all(r["gain_correct"]
               for r in report["white_balance"].values())
    assert not any(r["raw_correct"]
                   for r in report["white_balance"].values())


def test_invalid_observation_rejected():
    with pytest.raises(ao.AlphaObservationError):
        acr.classify_per_channel_gain({"magenta_a0": [1, 2, 3]})


def test_session_alpha_gain_fallback_opt_in():
    from backend import channel_observation, uv_orientation
    corners = {c: list(rgb) for c, rgb in
               uv_orientation.expected_corners("identity").items()}
    patches = {name: list(rgb) for name, rgb in
               channel_observation.predictions()[
                   "slot4_direct_rgb"].items()}
    provenance = {
        "source_kind": "synthetic_local", "variant": "white",
        "entry": 1019, "control_untouched": True,
        "synthetic_art": True, "recorded_by": "test",
        "recorded_at": "local",
    }
    alpha_wb = _wb(ao.simulate("alpha_blend_srgb"))
    without = observation_session.evaluate(
        corners, patches, provenance, alpha_patches=alpha_wb)
    assert without["verdict"] == "incompatible"
    assert without["alpha_raw"] is None
    with_fallback = observation_session.evaluate(
        corners, patches, provenance, alpha_patches=alpha_wb,
        alpha_gain_fallback=True)
    assert with_fallback["alpha"]["verdict"] == "classified"
    assert with_fallback["alpha"]["hypothesis"] == "alpha_blend_srgb"
    assert with_fallback["alpha_raw"]["verdict"] == "incompatible"
    assert with_fallback["verdict"] == "ready_for_review"
    assert with_fallback["native_ready"] is False
