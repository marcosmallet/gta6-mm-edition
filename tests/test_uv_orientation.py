"""Testes dos marcadores de orientação UV + classificador diedral."""

import pytest
from PIL import Image

from backend import uv_orientation as uo

# Operações do Pillow equivalentes a cada transformação nomeada.
PIL_OPS = {
    "identity": None,
    "rot90_cw": Image.Transpose.ROTATE_270,
    "rot180": Image.Transpose.ROTATE_180,
    "rot90_ccw": Image.Transpose.ROTATE_90,
    "flip_left_right": Image.Transpose.FLIP_LEFT_RIGHT,
    "flip_top_bottom": Image.Transpose.FLIP_TOP_BOTTOM,
    "transpose": Image.Transpose.TRANSPOSE,
    "transverse": Image.Transpose.TRANSVERSE,
}


def test_layout_is_asymmetric_under_all_dihedral_transforms():
    layouts = {tuple(uo.expected_corners(t)[c] for c in uo.CORNERS)
               for t in uo.TRANSFORMS}
    assert len(uo.TRANSFORMS) == 8
    assert len(layouts) == 8  # nenhuma transformação se confunde
    assert len(set(uo.CORNER_COLORS.values())) == 4


@pytest.mark.parametrize("transform", uo.TRANSFORMS)
def test_classifier_recovers_each_pillow_transform(transform):
    image = uo.synthetic_image(256)
    op = PIL_OPS[transform]
    if op is not None:
        image = image.transpose(op)
    result = uo.classify_image(image)
    assert result["verdict"] == "classified"
    assert result["transform"] == transform
    assert result["margin"] >= uo.MIN_MARGIN
    assert result["native_ready"] is False


def test_classifier_tolerates_moderate_noise_and_tint():
    observed = {c: tuple(min(255, v + 25) if v else 25 for v in rgb)
                for c, rgb in uo.expected_corners("flip_left_right").items()}
    result = uo.classify(observed)
    assert result["verdict"] == "classified"
    assert result["transform"] == "flip_left_right"


def test_classifier_refuses_incompatible_observation():
    # Tint forte/monocromático: todos os cantos cinza — nada se conclui.
    observed = {c: (128, 128, 128) for c in uo.CORNERS}
    result = uo.classify(observed)
    assert result["verdict"] == "incompatible"
    assert result["transform"] is None


def test_classifier_refuses_ambiguous_observation():
    # Média entre identidade e flip horizontal nos cantos que trocam.
    identity = uo.expected_corners("identity")
    flip = uo.expected_corners("flip_left_right")
    observed = {
        c: tuple((identity[c][i] + flip[c][i]) // 2 for i in range(3))
        for c in uo.CORNERS
    }
    result = uo.classify(observed)
    assert result["verdict"] in ("ambiguous", "incompatible")
    assert result["transform"] is None


def test_classifier_rejects_malformed_observation():
    with pytest.raises(uo.UvOrientationError):
        uo.classify({"tl": (255, 0, 0)})
    with pytest.raises(uo.UvOrientationError):
        uo.classify({c: (300, 0, 0) for c in uo.CORNERS})
    with pytest.raises(uo.UvOrientationError):
        uo.expected_corners("rot45")


def test_color_at_matches_synthetic_image():
    image = uo.synthetic_image(128).convert("RGB")
    for x, y in [(4, 4), (124, 4), (124, 124), (4, 124), (64, 64), (64, 4)]:
        assert image.getpixel((x, y)) == uo.color_at(x, y, 128)


def test_dds_readback_identity_within_tolerance():
    audit = uo.read_back(uo.build_orientation_dds())
    assert audit["readback_ok"] is True
    assert audit["dds_bytes"] == 1_398_244
    assert audit["max_error_checked"] <= uo.TOLERANCE
    assert audit["control_entry_untouched"] == 674
    assert audit["evidence"] == "D" and audit["native_ready"] is False
    checked = [level for level in audit["levels"] if level["checked"]]
    assert [level["size"] for level in checked] == [1024, 512, 256, 128, 64]
    assert all(level["classification"]["transform"] == "identity"
               for level in checked)


def test_pack_is_deterministic_and_validates():
    first, second = uo.build_orientation_pack(), uo.build_orientation_pack()
    assert first == second
    result = uo.validate_orientation_pack(first)
    assert result["valid"] is True
    assert result["manifest"]["format"] == "mm-orientation-pack/1"
    assert result["manifest"]["slot"] == 4
    with pytest.raises(uo.UvOrientationError):
        uo.validate_orientation_pack(b"not a zip")


def test_markdown_states_limits():
    text = uo.to_markdown()
    assert "native_ready=false" in text
    assert "evidência D" in text
    assert "674" in text
