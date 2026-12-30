"""Testes da amostragem em perspectiva (foto não alinhada)."""

import pytest
from PIL import Image

from backend import alpha_observation, capture_robustness, uv_orientation
from backend import perspective_sampling as ps

QUAD = ps.QUADS["perspective_trapezoid"]


def test_homography_round_trip():
    coeffs = ps.homography(ps._UV_CORNERS, QUAD)
    for uv, expected in zip(ps._UV_CORNERS, QUAD):
        mapped = ps.apply_homography(coeffs, *uv)
        assert mapped == pytest.approx(expected, abs=1e-6)


def test_homography_rejects_wrong_count():
    with pytest.raises(ps.PerspectiveSamplingError):
        ps.homography(((0, 0), (1, 0)), ((0, 0), (1, 0)))


def test_validate_quad_rejects_bowtie_and_small_and_outside():
    bowtie = ((80, 80), (560, 560), (560, 80), (80, 560))
    with pytest.raises(ps.PerspectiveSamplingError):
        ps.validate_quad(bowtie, (640, 640))
    small = ((80, 80), (110, 80), (110, 110), (80, 110))
    with pytest.raises(ps.PerspectiveSamplingError):
        ps.validate_quad(small, (640, 640))
    outside = ((80, 80), (700, 80), (560, 560), (80, 560))
    with pytest.raises(ps.PerspectiveSamplingError):
        ps.validate_quad(outside, (640, 640))
    concave = ((80, 80), (560, 80), (320, 320), (80, 560))
    with pytest.raises(ps.PerspectiveSamplingError):
        ps.validate_quad(concave, (640, 640))


@pytest.mark.parametrize("transform", uv_orientation.TRANSFORMS)
@pytest.mark.parametrize("quad_name", tuple(ps.QUADS))
def test_orientation_photo_recovers_transform(transform, quad_name):
    quad = ps.QUADS[quad_name]
    photo = ps._degrade(
        ps._warp(capture_robustness.transformed_image(transform, 512), quad),
        exposure=0.6, noise=6.0)
    verdict = ps.classify_orientation_photo(photo, quad)
    assert verdict["verdict"] == "classified"
    assert verdict["transform"] == transform
    assert verdict["native_ready"] is False


@pytest.mark.parametrize("hypothesis", alpha_observation.HYPOTHESES)
@pytest.mark.parametrize("quad_name", tuple(ps.QUADS))
def test_alpha_photo_recovers_hypothesis(hypothesis, quad_name):
    quad = ps.QUADS[quad_name]
    simulated = alpha_observation.simulate(hypothesis)
    source = Image.new("RGB", (600, 600))
    for index, (name, _rgb, _a) in enumerate(alpha_observation.PATCHES):
        col, row = index % 6, index // 6
        source.paste(tuple(round(c) for c in simulated[name]),
                     (col * 100, row * 300, (col + 1) * 100, (row + 1) * 300))
    photo = ps._degrade(ps._warp(source, quad), exposure=0.75, noise=4.0)
    verdict = ps.classify_alpha_photo(photo, quad)
    assert verdict["verdict"] == "classified"
    assert verdict["hypothesis"] == hypothesis
    assert verdict["native_ready"] is False


def test_wrong_quad_does_not_invent_classification():
    # Quadrilátero deslocado para o fundo: cantos escuros -> recusa.
    photo = ps._warp(capture_robustness.transformed_image("identity", 512),
                     QUAD)
    shifted = ((0, 0), (120, 0), (120, 120), (0, 120))
    verdict = ps.classify_orientation_photo(photo, shifted)
    assert verdict["verdict"] == "incompatible"
    assert verdict["transform"] is None


def test_sample_window_outside_image_refuses():
    image = Image.new("RGB", (200, 200), (255, 0, 0))
    quad = ((0, 0), (199, 0), (199, 199), (0, 199))
    with pytest.raises(ps.PerspectiveSamplingError):
        ps.sample_uv_points(image, quad, [(0.01, 0.01)])


def test_warp_report_all_correct_and_honest():
    report = ps.warp_report()
    assert report["orientation_correct"] == report["orientation_total"] == 32
    assert report["alpha_correct"] == report["alpha_total"] == 28
    assert report["evidence"] == "D"
    assert report["native_ready"] is False
    markdown = ps.to_markdown(report)
    assert "native_ready=false" in markdown
    assert "32/32" in markdown and "28/28" in markdown


FAMILY = {"slot4_direct_rgb", "color_tint_multiply_argb",
          "color_tint_multiply_abgr"}


@pytest.mark.parametrize("hypothesis", __import__(
    "backend.channel_observation", fromlist=["x"]).HYPOTHESES)
@pytest.mark.parametrize("quad_name", tuple(ps.QUADS))
def test_channel_photo_recovers_hypothesis_or_family(hypothesis, quad_name):
    from backend import channel_observation as co
    quad = ps.QUADS[quad_name]
    photo = ps._degrade(
        ps._warp(ps.channel_marker_image(hypothesis), quad),
        exposure=0.75, noise=4.0)
    verdict = ps.classify_channel_photo(photo, quad)
    assert verdict["native_ready"] is False
    assert verdict["method"] == "perspective_channel"
    if hypothesis in FAMILY:
        # Inseparável com sombreamento livre: ambíguo só na família.
        assert verdict["verdict"] == "ambiguous"
        assert hypothesis in verdict["candidates"]
        assert set(verdict["candidates"]) <= FAMILY
    else:
        assert verdict["verdict"] == "classified"
        assert verdict["hypothesis"] == hypothesis
    assert co.PATCH_NAMES == tuple(ps.sample_channel_patches(photo, quad))


def test_channel_wrong_quad_does_not_invent_classification():
    photo = ps._warp(ps.channel_marker_image("slot4_direct_rgb"), QUAD)
    shifted = ((0, 0), (120, 0), (120, 120), (0, 120))
    verdict = ps.classify_channel_photo(photo, shifted)
    assert verdict["verdict"] == "incompatible"
    assert verdict["hypothesis"] is None


def test_warp_report_channel_section():
    report = ps.warp_report()
    assert report["channel_correct"] == report["channel_total"] == 40
    markdown = ps.to_markdown(report)
    assert "40/40" in markdown


def test_degrade_noise_is_seeded_and_reproducible():
    # Image.effect_noise não aceita semente: os arneses variavam
    # entre execuções. Mesma semente => bytes idênticos; semente
    # diferente => ruído diferente, com desvio próximo do pedido.
    import statistics

    base = Image.new("RGB", (320, 320), (128, 128, 128))
    first = ps._degrade(base, noise=3.0)
    again = ps._degrade(base, noise=3.0)
    other = ps._degrade(base, noise=3.0, seed=8)
    assert first.tobytes() == again.tobytes()
    assert first.tobytes() != other.tobytes()
    values = list(first.split()[0].tobytes())
    assert statistics.mean(values) == pytest.approx(128, abs=0.5)
    assert statistics.pstdev(values) == pytest.approx(3.0, abs=0.3)
