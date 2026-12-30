"""Testes do marcador/classificador de alfa do slot 4 (sintético)."""

import random

import pytest

from backend import alpha_observation as ao
from backend import channel_observation, observation_session, uv_orientation


def test_marker_layout_is_6x2_alpha_steps_slot4_only():
    assert len(ao.PATCHES) == 12
    assert ao.ALPHAS == (0, 51, 102, 153, 204, 255)
    assert {rgb for _, rgb, _ in ao.PATCHES} == {(255, 0, 255), (0, 255, 255)}


def test_alpha_dds_same_size_as_pack_and_readback_ok():
    dds = ao.build_alpha_dds()
    assert len(dds) == 1_398_244  # mesmo tamanho do DDS do Pack v2
    audit = ao.read_back(dds)
    assert audit["readback_ok"] is True
    assert audit["max_error_checked"] <= ao.TOLERANCE
    assert audit["control_entry_untouched"] == 674
    assert audit["native_ready"] is False
    # Alfa sobrevive ao BC7 nos centros, inclusive 0 e 255.
    mip0 = audit["levels"][0]["samples"]
    got = {s["patch"]: s["got"][3] for s in mip0}
    assert got["magenta_a0"] <= 1
    assert got["cyan_a255"] >= 254


def test_readback_rejects_truncated_dds():
    with pytest.raises(ao.AlphaObservationError):
        ao.read_back(ao.build_alpha_dds()[:-16])


@pytest.mark.parametrize("hypothesis", ao.HYPOTHESES)
def test_each_hypothesis_classifies_as_itself(hypothesis):
    result = ao.classify(ao.simulate(hypothesis))
    assert result["verdict"] == "classified"
    assert result["hypothesis"] == hypothesis
    assert result["margin"] >= 15  # sem família inseparável
    assert result["native_ready"] is False


@pytest.mark.parametrize("hypothesis", ao.HYPOTHESES)
@pytest.mark.parametrize("base,shading", [
    ((240, 240, 238), 1.0),
    ((200, 205, 210), 0.6),
    ((180, 175, 170), 0.45),
])
def test_classification_survives_base_and_shading(hypothesis, base, shading):
    result = ao.classify(ao.simulate(hypothesis, base, shading))
    assert result["verdict"] == "classified"
    assert result["hypothesis"] == hypothesis


def test_classification_survives_capture_noise():
    rng = random.Random(7)
    for hypothesis in ao.HYPOTHESES:
        observed = ao.simulate(hypothesis, base=(200, 205, 210), shading=0.6)
        noisy = {name: [max(0, min(255, c + rng.gauss(0, 4))) for c in rgb]
                 for name, rgb in observed.items()}
        result = ao.classify(noisy)
        assert result["verdict"] == "classified", hypothesis
        assert result["hypothesis"] == hypothesis


def test_fitted_base_and_shading_recovered():
    result = ao.classify(ao.simulate("alpha_blend_srgb",
                                     base=(210, 215, 220), shading=0.7))
    assert result["fit"]["shading"] == pytest.approx(0.7, abs=0.01)
    assert result["fit"]["fitted_base"] == pytest.approx(
        [210, 215, 220], abs=1)


def test_unexplainable_observation_is_incompatible():
    # Patches todos cinza médio: nenhuma hipótese de alfa explica.
    observed = {name: [128, 128, 128] for name in ao.PATCH_NAMES}
    result = ao.classify(observed)
    assert result["verdict"] == "incompatible"
    assert result["hypothesis"] is None


def test_invalid_observation_rejected():
    with pytest.raises(ao.AlphaObservationError):
        ao.classify({"magenta_a0": [0, 0, 0]})
    observed = ao.simulate("alpha_blend_srgb")
    observed["cyan_a255"] = [0, 0, 999]
    with pytest.raises(ao.AlphaObservationError):
        ao.classify(observed)
    with pytest.raises(ao.AlphaObservationError):
        ao.simulate("alpha_desconhecido")


def test_separability_all_classified():
    margins = ao.separability()
    assert set(margins) == set(ao.HYPOTHESES)
    assert all(row["verdict"] == "classified"
               and row["classified_as"] == name
               for name, row in margins.items())


def _session_inputs():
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
    return corners, patches, provenance


def test_session_without_alpha_unchanged():
    corners, patches, provenance = _session_inputs()
    session = observation_session.evaluate(corners, patches, provenance)
    assert session["alpha"] is None
    assert session["verdict"] == "ready_for_review"


def test_session_with_classified_alpha_ready():
    corners, patches, provenance = _session_inputs()
    alpha = ao.simulate("alpha_cutout_half")
    session = observation_session.evaluate(
        corners, patches, provenance, alpha_patches=alpha)
    assert session["alpha"]["hypothesis"] == "alpha_cutout_half"
    assert session["verdict"] == "ready_for_review"
    assert session["native_ready"] is False


def test_session_with_incompatible_alpha_derails():
    corners, patches, provenance = _session_inputs()
    alpha = {name: [128, 128, 128] for name in ao.PATCH_NAMES}
    session = observation_session.evaluate(
        corners, patches, provenance, alpha_patches=alpha)
    assert session["alpha"]["verdict"] == "incompatible"
    assert session["verdict"] == "incompatible"


def test_markdown_states_limits():
    markdown = ao.to_markdown()
    assert "native_ready=false" in markdown
    assert "674" in markdown
    assert "alpha_premultiplied" in markdown
