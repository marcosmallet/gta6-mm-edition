"""Testes da legibilidade sintética de mips por filtro/fundo."""

import pytest
from PIL import Image

from backend import mip_legibility as ml


@pytest.fixture(scope="module")
def report():
    return ml.analyze()


def test_chart_is_synthetic_1024_with_all_stroke_bands():
    chart, bands = ml.synthetic_chart()
    assert chart.size == (1024, 1024) and chart.mode == "RGBA"
    assert [b["width"] for b in bands] == list(ml.STROKE_WIDTHS)
    assert chart.getchannel("A").getextrema() == (0, 255)


def test_mip_images_nine_levels_and_rejects_bad_input():
    chart, _ = ml.synthetic_chart()
    levels = list(ml.mip_images(chart, "box"))
    assert [im.size[0] for im in levels] == ml.SIZES
    with pytest.raises(ml.MipLegibilityError):
        list(ml.mip_images(chart, "nearest"))
    with pytest.raises(ml.MipLegibilityError):
        list(ml.mip_images(Image.new("RGBA", (8, 8)), "box"))


def test_report_shape_evidence_and_control(report):
    assert report["schema"] == "mm-mip-legibility/1"
    assert report["evidence"] == "D"
    assert report["native_ready"] is False
    assert report["control_674_touched"] is False
    assert report["target"]["entry"] == 1019
    assert len(report["rows"]) == len(ml.FILTERS) * 9 * len(ml.BACKGROUNDS)


def test_box_is_exact_reference(report):
    for row in report["rows"]:
        if row["filter"] == "box":
            assert row["mae_vs_box"] == 0.0
            assert row["psnr_vs_box_db"] is None
            assert row["contrast_retention"] == 1.0


def test_full_resolution_all_filters_identical(report):
    for row in report["rows"]:
        if row["size"] == 1024:
            assert row["mae_vs_box"] == 0.0


def test_box_preserves_thinner_stroke_than_others_at_64(report):
    at64 = {
        r["filter"]: r["min_legible_stroke_px"]
        for r in report["rows"]
        if r["size"] == 64 and r["background"] == "claro"
    }
    assert at64["box"] == 16
    assert all(at64[name] > at64["box"] for name in at64 if name != "box")


def test_bilinear_is_worst_contrast_at_distance(report):
    summary = report["summary"]
    for bg in ml.BACKGROUNDS:
        retentions = {
            name: summary[name][bg]["mean_contrast_retention"]
            for name in ml.FILTERS
            if name != "box"
        }
        assert min(retentions, key=retentions.get) == "bilinear"
        assert max(retentions, key=retentions.get) == "lanczos"


def test_no_stroke_legible_at_16(report):
    for row in report["rows"]:
        if row["size"] == 16:
            assert row["min_legible_stroke_px"] is None


def test_dark_background_has_lower_mae_than_light(report):
    # Traço azul-marinho sobre preto: contraste de origem baixo.
    for name in ml.FILTERS:
        if name == "box":
            continue
        assert (
            report["summary"][name]["escuro"]["mean_mae_vs_box"]
            < report["summary"][name]["claro"]["mean_mae_vs_box"]
        )


def test_markdown_states_limits(report):
    text = ml.render_markdown(report)
    assert "native_ready=false" in text
    assert "674" in text
    assert "| box | claro |" in text
    with pytest.raises(ml.MipLegibilityError):
        ml.render_markdown({"schema": "outro"})


def test_box_alpha_mass_drift_is_smallest(report):
    drifts = {name: report["alpha_mass"][name]["max_drift"] for name in ml.FILTERS}
    assert min(drifts, key=drifts.get) == "box"
    assert drifts["box"] < 0.001
    assert all(drifts[name] > 10 * drifts["box"] for name in drifts if name != "box")
    assert set(report["alpha_mass"]["box"]["by_size"]) == set(ml.SIZES)


def test_box_is_registered_default_filter(report):
    from backend import dds_author

    assert report["recommended_default_filter"] == "box"
    assert dds_author.DEFAULT_FILTER == "box"
    text = ml.render_markdown(report)
    assert "Massa de alfa" in text
    assert "BOX é o filtro padrão" in text
