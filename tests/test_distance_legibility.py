import math

import pytest

from backend.distance_legibility import (
    DistanceLegibilityError,
    analyze,
    angular_arcmin,
    assess,
    char_height_cm,
    classify_angular,
    classify_screen,
    effective_screen_px,
    min_char_px,
    mip_level,
    render_markdown,
)


def test_char_height_scales_with_assumed_print_width():
    assert char_height_cm(1024, 25.0) == 25.0
    assert char_height_cm(512, 20.0) == 10.0


def test_angular_size_halves_when_distance_doubles():
    near = angular_arcmin(64, 25.0, 2.0)
    far = angular_arcmin(64, 25.0, 4.0)
    assert far == pytest.approx(near / 2, rel=0.01)


def test_min_char_px_inverts_angular_threshold():
    px = min_char_px(25.0, 3.0, 10.0)
    assert angular_arcmin(px, 25.0, 3.0) >= 10.0
    assert angular_arcmin(px - 1, 25.0, 3.0) < 10.0


def test_reference_scenario_numbers():
    # Estampa assumida de 25 cm, leitura confortável (10′).
    assert [min_char_px(25.0, d, 10.0) for d in (1, 2, 3, 5, 10)] == [
        12, 24, 36, 60, 120,
    ]


def test_min_char_px_grows_with_distance_and_shrinks_with_print():
    assert min_char_px(25.0, 5.0, 10.0) > min_char_px(25.0, 1.0, 10.0)
    assert min_char_px(30.0, 3.0, 10.0) < min_char_px(15.0, 3.0, 10.0)


def test_classify_angular_boundaries():
    assert classify_angular(20.0) == "relance"
    assert classify_angular(10.0) == "confortavel"
    assert classify_angular(5.0) == "limiar_20_20"
    assert classify_angular(4.9) == "abaixo_do_limiar"


def test_mip_level_matches_texture_pyramid():
    assert [mip_level(s) for s in (1024, 512, 256, 128, 64, 32, 4)] == [
        0, 1, 2, 3, 4, 5, 8,
    ]
    assert mip_level(2048) == 0


def test_effective_screen_px_and_classes():
    assert effective_screen_px(64, 128) == 8.0
    assert classify_screen(10.0) == "confortavel"
    assert classify_screen(6.0) == "limiar"
    assert classify_screen(5.9) == "abaixo_do_limiar"


def test_screen_minima_in_report():
    rows = {r["screen_width_px"]: r for r in analyze()["screen"]}
    assert rows[128]["min_char_px_confortavel"] == 80
    assert rows[64]["min_char_px_confortavel"] == 160
    assert rows[64]["mip_level"] == 4


def test_assess_combines_both_lenses_without_elevating_evidence():
    result = assess(64, 25.0, 3.0, 128)
    assert result["angular_class"] == "confortavel"
    assert result["screen_class"] == "limiar"
    assert result["evidence"] == "D"
    assert result["native_ready"] is False


def test_analyze_is_deterministic_and_marks_assumptions():
    report = analyze()
    assert report == analyze()
    assert report["native_ready"] is False
    assert "desconhecida (F)" in report["assumptions"]["real_print_width"]
    assert len(report["angular"]) == 20
    assert len(report["screen"]) == 6


def test_render_markdown_states_limits():
    text = render_markdown(analyze())
    assert "Evidência D" in text
    assert "native_ready=false" in text
    assert "674" in text
    assert "12 px a 1 m" in text


@pytest.mark.parametrize(
    "call",
    [
        lambda: char_height_cm(0, 25.0),
        lambda: angular_arcmin(64, 25.0, -1.0),
        lambda: min_char_px(25.0, 3.0, math.inf),
        lambda: mip_level(0),
        lambda: effective_screen_px(True, 128),
        lambda: classify_angular(-1.0),
        lambda: classify_screen(math.nan),
    ],
)
def test_invalid_parameters_are_refused(call):
    with pytest.raises(DistanceLegibilityError):
        call()
