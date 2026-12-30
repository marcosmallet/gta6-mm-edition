"""Testes da sessão conjunta de observação (orientação + canais)."""

import pytest

from backend import channel_observation as co
from backend import observation_session as obs
from backend import uv_orientation as uv


def provenance(**overrides):
    base = {
        "source_kind": "authorized_capture",
        "variant": "white",
        "entry": 1019,
        "control_untouched": True,
        "synthetic_art": True,
        "recorded_by": "titular",
        "recorded_at": "2026-12-18",
    }
    base.update(overrides)
    return base


def corners(transform="identity"):
    return {c: list(rgb)
            for c, rgb in uv.expected_corners(transform).items()}


def patches(hypothesis="slot4_direct_rgb"):
    return {name: list(rgb)
            for name, rgb in co.predictions()[hypothesis].items()}


def test_synthetic_session_ready_for_review_via_family_ambiguity():
    result = obs.synthetic_session()
    assert result["verdict"] == "ready_for_review"
    assert result["orientation"]["transform"] == "identity"
    assert result["channel"]["verdict"] == "ambiguous"
    assert result["channel_family_ambiguity"] is True
    assert set(result["channel"]["candidates"]) <= obs.DIRECT_TINT_FAMILY
    assert result["native_ready"] is False
    assert result["evidence"] == "D"
    assert result["control_entry_untouched"] == 674


def test_classified_channel_and_rotated_orientation():
    result = obs.evaluate(corners("rot90_cw"), patches("perm_bgr"),
                          provenance())
    assert result["verdict"] == "ready_for_review"
    assert result["orientation"]["transform"] == "rot90_cw"
    assert result["channel"]["hypothesis"] == "perm_bgr"
    assert result["channel_family_ambiguity"] is False


@pytest.mark.parametrize("overrides", [
    {"entry": 674},
    {"control_untouched": False},
    {"synthetic_art": False},
    {"source_kind": "internet"},
    {"recorded_by": ""},
])
def test_bad_provenance_blocks_session(overrides):
    result = obs.evaluate(corners(), patches(), provenance(**overrides))
    assert result["verdict"] == "blocked_provenance"
    assert result["provenance_problems"]


def test_missing_provenance_field_blocks():
    prov = provenance()
    del prov["variant"]
    result = obs.evaluate(corners(), patches(), prov)
    assert result["verdict"] == "blocked_provenance"
    assert any("variant" in p for p in result["provenance_problems"])


def test_incompatible_corners_make_session_incompatible():
    bad = {c: [10, 200, 90] for c in uv.CORNERS}
    result = obs.evaluate(bad, patches(), provenance())
    assert result["orientation"]["verdict"] == "incompatible"
    assert result["verdict"] == "incompatible"


def test_incompatible_patches_make_session_incompatible():
    noise = {name: [200.0, 30.0, 160.0] for name in co.PATCH_NAMES}
    result = obs.evaluate(corners(), noise, provenance())
    assert result["channel"]["verdict"] == "incompatible"
    assert result["verdict"] == "incompatible"


def test_ambiguous_orientation_is_inconclusive():
    # Cantos todos cinza: nenhuma transformação se separa.
    gray = {c: [128, 128, 128] for c in uv.CORNERS}
    result = obs.evaluate(gray, patches("grayscale_luma"), provenance())
    assert result["orientation"]["verdict"] in ("ambiguous",
                                                "incompatible")
    assert result["verdict"] in ("inconclusive", "incompatible")
    assert result["verdict"] != "ready_for_review"


def test_provenance_must_be_object():
    with pytest.raises(obs.ObservationSessionError):
        obs.validate_provenance("captura")


def test_markdown_documents_rules_without_elevating():
    md = obs.to_markdown()
    assert "ready_for_review" in md
    assert "blocked_provenance" in md
    assert "native_ready=false" in md
    assert "674" in md


def _photo_session(transform="identity", hypothesis="slot4_direct_rgb",
                   alpha_hypothesis=None, exposure=0.6, **prov_overrides):
    from backend import alpha_observation as ao
    from backend import capture_robustness as cr
    from backend import perspective_sampling as ps
    quad = ps.QUADS["perspective_trapezoid"]
    orientation_photo = (ps._degrade(
        ps._warp(cr.transformed_image(transform, 512), quad),
        exposure=exposure, noise=6.0), quad)
    channel_photo = (ps._degrade(
        ps._warp(ps.channel_marker_image(hypothesis), quad),
        exposure=0.75, noise=4.0), quad)
    alpha_photo = None
    if alpha_hypothesis is not None:
        from PIL import Image
        simulated = ao.simulate(alpha_hypothesis)
        source = Image.new("RGB", (600, 600))
        for index, (name, _rgb, _a) in enumerate(ao.PATCHES):
            col, row = index % 6, index // 6
            source.paste(tuple(round(c) for c in simulated[name]),
                         (col * 100, row * 300, (col + 1) * 100,
                          (row + 1) * 300))
        alpha_photo = (ps._degrade(ps._warp(source, quad),
                                   exposure=0.75, noise=4.0), quad)
    return obs.evaluate_photo(
        orientation_photo, channel_photo,
        provenance(source_kind="synthetic_local", **prov_overrides),
        alpha_photo=alpha_photo)


def test_evaluate_photo_ready_for_review_via_family_ambiguity():
    result = _photo_session()
    assert result["verdict"] == "ready_for_review"
    assert result["orientation"]["transform"] == "identity"
    assert result["channel"]["verdict"] == "ambiguous"
    assert result["channel_family_ambiguity"] is True
    assert result["sampling"]["method"] == "perspective_median"
    assert set(result["sampling"]["quads"]) == {"orientation", "channel"}
    assert result["native_ready"] is False


def test_evaluate_photo_recovers_transform_and_alpha():
    result = _photo_session(transform="rot90_cw", hypothesis="perm_grb",
                            alpha_hypothesis="alpha_blend_srgb")
    assert result["verdict"] == "ready_for_review"
    assert result["orientation"]["transform"] == "rot90_cw"
    assert result["channel"]["hypothesis"] == "perm_grb"
    assert result["alpha"]["hypothesis"] == "alpha_blend_srgb"
    assert "alpha" in result["sampling"]["quads"]


def test_evaluate_photo_blocked_provenance_and_bad_shape():
    result = _photo_session(entry=674)
    assert result["verdict"] == "blocked_provenance"
    with pytest.raises(obs.ObservationSessionError):
        obs.evaluate_photo("not-a-photo", "also-not", provenance())
