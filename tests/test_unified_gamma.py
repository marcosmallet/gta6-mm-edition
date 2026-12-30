"""Testes do ajuste conjunto de gamma do marcador unificado.

Subconjunto deliberado: cada classificação conjunta roda a grade de
gamma × 560 combinações (~segundos), então o arnês completo vive no
relatório do envelope (docs/UNIFIED_GAMMA.md), não na suíte.
"""

import pytest
from PIL import Image

from backend import unified_capture_robustness as ucr
from backend import unified_gamma as ug
from backend import unified_marker as um

BLEND_SRGB = ("identity", "slot4_direct_rgb", "alpha_blend_srgb")
BLEND_LINEAR = ("rot90_cw", "perm_grb", "alpha_blend_linear")


def _judged(case, result):
    return ug._judge(case, result["classification"])


def test_gamma_half_no_longer_misreads_blend_srgb_as_linear():
    observed = ug.apply_gamma(um.simulate_by_transform(*BLEND_SRGB), 0.5)
    # Sem correção, o classificador robusto resolve o alfa errado.
    raw = ucr.classify_by_transform(observed)
    assert raw["dimensions"]["alpha"]["resolved"]
    assert raw["dimensions"]["alpha"]["value"] == "alpha_blend_linear"
    # Com o ajuste conjunto, gamma e alfa voltam à verdade.
    result = ug.classify_by_transform_gamma(observed)
    assert result["gamma_estimate"] == pytest.approx(0.5, abs=0.03)
    judged = _judged(BLEND_SRGB, result)
    assert judged["transform"] == "ok"
    assert judged["alpha"] == "ok"
    assert judged["channel"] in ("ok", "family-ok")
    assert result["gamma_margin_alpha"] is not None
    assert result["gamma_margin_alpha"] > 0


def test_clean_capture_does_not_invent_gamma():
    observed = um.simulate_by_transform(*BLEND_SRGB)
    result = ug.classify_by_transform_gamma(observed)
    assert result["gamma_estimate"] == pytest.approx(1.0, abs=0.03)
    judged = _judged(BLEND_SRGB, result)
    assert judged["alpha"] == "ok"
    assert "WRONG" not in judged.values()


def test_gamma_above_one_recovers_blend_linear():
    observed = ug.apply_gamma(um.simulate_by_transform(*BLEND_LINEAR),
                              1.4)
    result = ug.classify_by_transform_gamma(observed)
    assert result["gamma_estimate"] == pytest.approx(1.4, abs=0.05)
    judged = _judged(BLEND_LINEAR, result)
    assert judged == {"transform": "ok", "channel": "ok",
                      "alpha": "ok"}


def test_photo_envelope_spot_checks_have_no_wrong_dimension():
    scenarios = [row for row in ug.ENVELOPE_SCENARIOS
                 if row[0] in ("pequena_64", "combinada_96")]
    report = ug.envelope_report(cases=ucr.HARNESS_CASES[:3],
                                scenarios=scenarios)
    assert report["native_ready"] is False
    assert report["control_entry_untouched"] == 674
    for row in report["rows"]:
        for counts in row["counts"].values():
            assert "WRONG" not in counts
        assert row["counts"]["transform"].get("ok") == 3
        assert row["counts"]["alpha"].get("ok") == 3


def test_apply_gamma_rejects_non_positive():
    with pytest.raises(ug.UnifiedGammaError):
        ug.apply_gamma(um.simulate_by_transform(*BLEND_SRGB), 0.0)


def test_classify_photo_small_print():
    size = 96
    image = um.render_observed_image(*BLEND_LINEAR, size=512).resize(
        (size, size), Image.BOX)
    quad = [(0, 0), (size - 1, 0), (size - 1, size - 1), (0, size - 1)]
    result = ug.classify_photo(image, quad)
    judged = _judged(BLEND_LINEAR, result)
    assert judged == {"transform": "ok", "channel": "ok",
                      "alpha": "ok"}
    assert result["evidence"] == "D"
