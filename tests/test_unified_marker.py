"""Testes do marcador unificado (orientação + canais + alfa)."""

import pytest
from PIL import Image

from backend import channel_observation, perspective_sampling, uv_orientation
from backend import unified_marker as um

PROVENANCE = {
    "source_kind": "synthetic_local",
    "variant": "white",
    "entry": 1019,
    "control_untouched": True,
    "synthetic_art": True,
    "recorded_by": "test_unified_marker",
    "recorded_at": "local",
}


def test_layout_regions_do_not_overlap():
    boxes = [box for _group, _name, box, _rgba in um.REGIONS]
    assert len(boxes) == 22
    for i, (u0, v0, u1, v1) in enumerate(boxes):
        for other in boxes[i + 1:]:
            overlap = (min(u1, other[2]) > max(u0, other[0])
                       and min(v1, other[3]) > max(v0, other[1]))
            assert not overlap


def test_alpha_rows_have_extreme_luma():
    lumas = [0.299 * r + 0.587 * g + 0.114 * b
             for _name, (r, g, b) in um.ALPHA_ROWS]
    assert max(lumas) > 220 and min(lumas) < 60


def test_dds_readback_same_size_as_pack():
    audit = um.read_back(um.build_unified_dds())
    assert audit["dds_bytes"] == 1_398_244
    assert audit["readback_ok"] is True
    assert audit["max_error_checked"] <= um.TOLERANCE
    assert audit["control_entry_untouched"] == 674
    assert audit["native_ready"] is False


def test_apply_channel_matches_channel_predictions():
    predictions = channel_observation.predictions()
    from backend.mask_flags import MARKER_PATCHES
    for hypothesis, patches in predictions.items():
        for name, rgb in MARKER_PATCHES:
            assert um.apply_channel(hypothesis, rgb) == pytest.approx(
                patches[name])


@pytest.mark.parametrize("transform", uv_orientation.TRANSFORMS)
def test_render_matches_simulation_at_placed_centers(transform):
    image = um.render_observed_image(
        transform, "perm_grb", "alpha_blend_srgb", size=512)
    simulated = um.simulate_by_transform(
        transform, "perm_grb", "alpha_blend_srgb")[transform]
    for (group, name, _uv), (u, v) in zip(
            um.SAMPLE_POINTS, um.placed_centers(transform), strict=True):
        got = image.getpixel((min(511, int(u * 512)),
                              min(511, int(v * 512))))
        assert got == pytest.approx(simulated[group][name], abs=1)


@pytest.mark.parametrize("transform", uv_orientation.TRANSFORMS)
def test_direct_family_ambiguous_but_dimensions_resolved(transform):
    verdict = um.classify_by_transform(um.simulate_by_transform(
        transform, "slot4_direct_rgb", "alpha_blend_srgb"))
    assert verdict["verdict"] == "ambiguous"
    assert verdict["channel_family_ambiguity"] is True
    assert verdict["best"]["transform"] == transform
    assert verdict["best"]["alpha"] == "alpha_blend_srgb"
    assert verdict["dimensions"]["transform"]["resolved"] is True
    assert verdict["dimensions"]["alpha"]["resolved"] is True
    assert verdict["dimensions"]["channel"]["resolved"] is False
    assert verdict["combinations_scored"] == 560
    assert verdict["native_ready"] is False


@pytest.mark.parametrize("channel,alpha", [
    ("perm_grb", "alpha_blend_linear"),
    ("grayscale_luma", "alpha_blend_srgb"),
    ("grayscale_luma", "alpha_blend_linear"),
    ("red_mask_tinted", "alpha_inverted_blend"),
    ("perm_bgr", "alpha_cutout_half"),
    ("slot4_direct_rgb", "alpha_ignored"),
])
def test_joint_classification_recovers_combination(channel, alpha):
    verdict = um.classify_by_transform(um.simulate_by_transform(
        "rot90_cw", channel, alpha))
    if channel == "slot4_direct_rgb":
        assert verdict["channel_family_ambiguity"] is True
    else:
        assert verdict["verdict"] == "classified"
        assert verdict["combination"] == {
            "transform": "rot90_cw", "channel": channel, "alpha": alpha}


def test_alpha_inverted_still_resolves_transform():
    # Alfa invertido apaga os patches opacos (cantos/canais viram
    # base); a informação migra para os patches de alfa 0.
    verdict = um.classify_by_transform(um.simulate_by_transform(
        "transpose", "perm_grb", "alpha_inverted_blend"))
    assert verdict["best"]["transform"] == "transpose"
    assert verdict["best"]["alpha"] == "alpha_inverted_blend"
    assert verdict["dimensions"]["transform"]["resolved"] is True


def test_direct_inverted_is_family_only_not_perm_degenerate():
    # Amarelo/azul seriam invariantes a perm_grb com alfa invertido
    # (RMSE 0 nas duas); o azure quebra a degenerescência.
    verdict = um.classify_by_transform(um.simulate_by_transform(
        "identity", "slot4_direct_rgb", "alpha_inverted_blend"))
    assert verdict["channel_family_ambiguity"] is True
    assert all(c["channel"] in um.DIRECT_TINT_FAMILY
               for c in verdict["candidates"])


def test_uniform_image_is_incompatible():
    observed = {transform: {"corners": {}, "channel": {}, "alpha": {}}
                for transform in uv_orientation.TRANSFORMS}
    for transform in uv_orientation.TRANSFORMS:
        for group, name, _uv in um.SAMPLE_POINTS:
            observed[transform][group][name] = [30, 30, 32]
    verdict = um.classify_by_transform(observed)
    assert verdict["verdict"] == "incompatible"
    assert verdict["combination"] is None
    assert verdict["dimensions"]["transform"]["value"] is None


def test_classify_rejects_missing_candidate():
    observed = um.simulate_by_transform(
        "identity", "slot4_direct_rgb", "alpha_blend_srgb")
    del observed["rot180"]
    with pytest.raises(um.UnifiedMarkerError):
        um.classify_by_transform(observed)


def test_photo_session_ready_for_review():
    session = um.synthetic_session()
    assert session["verdict"] == "ready_for_review"
    classification = session["classification"]
    assert classification["best"]["transform"] == "identity"
    assert classification["best"]["alpha"] == "alpha_blend_srgb"
    assert classification["channel_family_ambiguity"] is True
    assert session["native_ready"] is False


@pytest.mark.parametrize("quad_name", tuple(perspective_sampling.QUADS))
def test_photo_recovers_rotated_combination(quad_name):
    quad = perspective_sampling.QUADS[quad_name]
    image = um.render_observed_image(
        "rot90_cw", "perm_grb", "alpha_blend_linear", size=512)
    photo = perspective_sampling._degrade(
        perspective_sampling._warp(image, quad), exposure=0.85, noise=3.0)
    session = um.evaluate_photo(photo, quad, PROVENANCE)
    assert session["verdict"] == "ready_for_review"
    assert session["classification"]["combination"] == {
        "transform": "rot90_cw", "channel": "perm_grb",
        "alpha": "alpha_blend_linear"}


def test_photo_without_provenance_is_blocked():
    quad = perspective_sampling.QUADS["inset_aligned"]
    photo = perspective_sampling._warp(
        um.render_observed_image(
            "identity", "slot4_direct_rgb", "alpha_blend_srgb", size=512),
        quad)
    session = um.evaluate_photo(photo, quad, {"source_kind": "x"})
    assert session["verdict"] == "blocked_provenance"
    assert session["provenance_problems"]


def test_wrong_quad_does_not_invent_classification():
    quad = perspective_sampling.QUADS["perspective_trapezoid"]
    photo = perspective_sampling._warp(
        um.render_observed_image(
            "identity", "slot4_direct_rgb", "alpha_blend_srgb", size=512),
        quad)
    shifted = ((0, 0), (120, 0), (120, 120), (0, 120))
    verdict = um.classify_photo(photo, shifted)
    assert verdict["verdict"] == "incompatible"


def test_synthetic_image_is_rgba_1024():
    image = um.synthetic_image()
    assert image.mode == "RGBA" and image.size == (1024, 1024)
    assert isinstance(image, Image.Image)


def test_azure_row_alpha_decreases_in_u():
    # Regressão 19/12/2026: com as duas linhas de alfa crescentes em
    # u, o ajuste espacial/local absorvia o sinal do alfa (margem
    # 4,62 sob gamma 0,5 + sombra 0,7, abaixo do portão 6). A linha
    # azure invertida decorrelaciona alfa de posição: margem 7,94.
    centers = {name: uv for group, name, uv in um.SAMPLE_POINTS
               if group == "alpha"}
    yellow_u = [centers[f"yellow_a{a}"][0] for a in (0, 51, 102, 153, 204, 255)]
    azure_u = [centers[f"azure_a{a}"][0] for a in (0, 51, 102, 153, 204, 255)]
    assert yellow_u == sorted(yellow_u)
    assert azure_u == sorted(azure_u, reverse=True)


def test_alpha_margin_resolves_under_shadow_and_gamma():
    from backend import unified_gamma as ug
    from backend import unified_local_light as ull
    from backend import unified_spatial_shading as uss

    truth = ("identity", "slot4_direct_rgb", "alpha_blend_srgb")
    degraded = ug.apply_gamma(
        ull.degrade_local(um.simulate_by_transform(*truth), shadow=0.7,
                          center=(-0.25, 0.2), sigma=0.2), 0.5)
    corrected = ug.apply_gamma(degraded, 2.0)
    verdict = uss.classify_by_transform(
        corrected, radial=True, local_center=(-0.25, 0.2), local_sigma=0.2)
    judged = uss._judge(truth, verdict)
    assert judged["alpha"] == "ok"
    assert verdict["dimensions"]["alpha"]["margin"] >= um.MIN_MARGIN
    assert "WRONG" not in judged.values()
    assert verdict["native_ready"] is False
    assert verdict["control_entry_untouched"] == 674
