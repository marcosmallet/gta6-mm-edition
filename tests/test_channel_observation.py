"""Testes do classificador de observação dos marcadores R/G/B."""

import pytest

from backend import channel_observation as co


def observed(hypothesis, shading=1.0):
    return {
        name: [min(255.0, c * shading) for c in rgb]
        for name, rgb in co.predictions()[hypothesis].items()
    }


def test_predictions_cover_all_hypotheses_and_patches():
    preds = co.predictions()
    assert len(preds) == 10  # direto, 2 tints, cinza, máscara R, 5 perms
    for predicted in preds.values():
        assert set(predicted) == set(co.PATCH_NAMES)
    assert preds["slot4_direct_rgb"]["red"] == (255.0, 0.0, 0.0)
    assert preds["color_tint_multiply_argb"]["white"] == (220.0, 227.0, 229.0)
    assert preds["color_tint_multiply_abgr"]["white"] == (229.0, 227.0, 220.0)


@pytest.mark.parametrize(
    "hypothesis",
    ["grayscale_luma", "red_mask_tinted", "perm_rbg", "perm_grb",
     "perm_gbr", "perm_brg", "perm_bgr"],
)
def test_separable_hypotheses_classify(hypothesis):
    result = co.classify(observed(hypothesis))
    assert result["verdict"] == "classified"
    assert result["hypothesis"] == hypothesis
    assert result["margin"] >= 79
    assert result["native_ready"] is False
    assert result["evidence"] == "E"  # classificar não eleva hipótese


@pytest.mark.parametrize(
    "hypothesis",
    ["slot4_direct_rgb", "color_tint_multiply_argb",
     "color_tint_multiply_abgr"],
)
def test_direct_vs_tint_family_is_ambiguous(hypothesis):
    # ColorTint quase neutro + sombreamento livre: recusar concluir.
    result = co.classify(observed(hypothesis))
    assert result["verdict"] == "ambiguous"
    assert result["hypothesis"] is None
    assert set(result["candidates"]) == {
        "slot4_direct_rgb",
        "color_tint_multiply_argb",
        "color_tint_multiply_abgr",
    }
    assert result["margin"] < co.MIN_MARGIN


def test_shading_is_fitted_not_assumed():
    result = co.classify(observed("perm_bgr", shading=0.55))
    assert result["verdict"] == "classified"
    assert result["hypothesis"] == "perm_bgr"
    best = result["scores"][0]
    assert best["shading"] == pytest.approx(0.55, abs=0.01)
    assert best["rmse"] < 0.01


def test_moderate_noise_still_classifies_separable():
    noisy = observed("grayscale_luma")
    noisy["red"] = [c + 8 for c in noisy["red"]]
    noisy["blue"] = [max(0.0, c - 6) for c in noisy["blue"]]
    result = co.classify(noisy)
    assert result["verdict"] == "classified"
    assert result["hypothesis"] == "grayscale_luma"


def test_incompatible_observation_is_refused():
    # Todos os patches magenta: nenhuma hipótese explica.
    result = co.classify({name: [255, 0, 255] for name in co.PATCH_NAMES})
    assert result["verdict"] == "incompatible"
    assert result["hypothesis"] is None
    assert result["scores"][0]["rmse"] > co.MAX_RMSE


def test_malformed_observation_is_rejected():
    with pytest.raises(co.ChannelObservationError):
        co.classify({"red": [255, 0, 0]})
    with pytest.raises(co.ChannelObservationError):
        co.classify({name: [300, 0, 0] for name in co.PATCH_NAMES})
    with pytest.raises(co.ChannelObservationError):
        co.classify({name: [255, 0] for name in co.PATCH_NAMES})
    extra = observed("slot4_direct_rgb")
    extra["magenta"] = [255, 0, 255]
    with pytest.raises(co.ChannelObservationError):
        co.classify(extra)


def test_separability_report_bounds_tint_deviation():
    sep = co.separability()
    assert sep["direct_vs_tint_inseparable"] is True
    assert sep["direct_vs_tint_max_channel_deviation"] == 35.0
    assert sep["evidence"] == "D"
    assert sep["native_ready"] is False
    for name, row in sep["hypotheses"].items():
        if name.startswith("perm_") or name in (
            "grayscale_luma", "red_mask_tinted",
        ):
            assert row["verdict"] == "classified"
            assert row["rival_rmse"] >= 79


def test_markdown_states_limits():
    text = co.to_markdown()
    assert "inseparáveis" in text
    assert "native_ready=false" in text
    assert "674" in text


def test_uniform_dark_observation_is_incompatible_not_ambiguous():
    # Fundo uniforme (quadrilátero errado na foto) cabia em qualquer
    # hipótese com sombreamento baixo; faixa dinâmica recusa.
    uniform = {name: [24.0, 24.0, 28.0] for name in co.PATCH_NAMES}
    result = co.classify(uniform)
    assert result["verdict"] == "incompatible"
    assert result["hypothesis"] is None
    assert result["dynamic_range"] < co.MIN_DYNAMIC_RANGE


def test_low_but_real_exposure_still_classifies():
    result = co.classify(observed("perm_bgr", shading=0.2))
    assert result["dynamic_range"] >= co.MIN_DYNAMIC_RANGE
    assert result["verdict"] == "classified"
    assert result["hypothesis"] == "perm_bgr"
