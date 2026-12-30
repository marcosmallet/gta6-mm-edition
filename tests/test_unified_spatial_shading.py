"""Testes do sombreamento espacial do marcador unificado.

Subconjunto deliberado: cada classificação espacial roda as 560
combinações com alternância (~1–2 s), então o arnês completo vive
no relatório (docs/UNIFIED_SPATIAL_SHADING.md), não na suíte.
"""

import pytest
from PIL import Image

from backend import perspective_sampling
from backend import unified_capture_robustness as ucr
from backend import unified_marker as um
from backend import unified_spatial_shading as uss

PROVENANCE = {
    "source_kind": "synthetic_local",
    "variant": "white",
    "entry": 1019,
    "control_untouched": True,
    "synthetic_art": True,
    "recorded_by": "test_unified_spatial_shading",
    "recorded_at": "local",
}
BLEND_SRGB = ("identity", "slot4_direct_rgb", "alpha_blend_srgb")
BLEND_LINEAR = ("rot90_cw", "perm_grb", "alpha_blend_linear")
PREMULTIPLIED = ("rot90_ccw", "perm_bgr", "alpha_premultiplied")


def _classify(truth, **kwargs):
    observed = uss.degrade_spatial(um.simulate_by_transform(*truth),
                                   **kwargs)
    return uss.classify_by_transform(observed)


def test_strong_gradient_global_refuses_spatial_recovers():
    observed = uss.degrade_spatial(um.simulate_by_transform(*BLEND_SRGB),
                                   gx=0.8, gy=0.4)
    global_verdict = ucr.classify_by_transform(observed)
    assert global_verdict["verdict"] == "incompatible"
    verdict = uss.classify_by_transform(observed)
    judged = uss._judge(BLEND_SRGB, verdict)
    assert judged["transform"] == "ok"
    assert judged["alpha"] == "ok"
    assert judged["channel"] in ("ok", "family-ok")
    gx, gy = verdict["fit"]["gradient"]
    assert gx == pytest.approx(0.8, abs=0.15)
    assert gy == pytest.approx(0.4, abs=0.25)
    assert verdict["combinations_scored"] == 560
    assert verdict["native_ready"] is False
    assert verdict["control_entry_untouched"] == 674


def test_clean_capture_does_not_invent_gradient():
    verdict = _classify(BLEND_SRGB)
    gx, gy = verdict["fit"]["gradient"]
    assert abs(gx) < 0.05
    assert abs(gy) < 0.05
    assert "WRONG" not in uss._judge(BLEND_SRGB, verdict).values()


def test_blend_linear_under_gradient():
    verdict = _classify(BLEND_LINEAR, gx=0.4, gy=0.2)
    assert uss._judge(BLEND_LINEAR, verdict) == {
        "transform": "ok", "channel": "ok", "alpha": "ok"}
    gx, gy = verdict["fit"]["gradient"]
    assert gx == pytest.approx(0.4, abs=0.1)
    assert gy == pytest.approx(0.2, abs=0.1)


def test_gradient_with_white_balance_and_noise():
    truth = ("rot180", "grayscale_luma", "alpha_inverted_blend")
    verdict = _classify(truth, gx=0.8, gy=-0.5,
                        gains=(1.15, 1.0, 0.82),
                        offsets=(8.0, -4.0, 10.0), noise=3.0, seed=3)
    judged = uss._judge(truth, verdict)
    assert judged["transform"] == "ok"
    assert judged["alpha"] == "ok"
    assert judged["channel"] in ("ok", "family-ok")


def test_saturated_gradient_refuses_instead_of_resolving_wrong():
    # 19/12/2026: com a linha azure invertida, gx=1,2 já não satura
    # acima do portão (fração 0,076) e classifica corretamente; o
    # cenário saturado do portão passa a gx=1,6.
    verdict = _classify(PREMULTIPLIED, gx=1.6, gy=0.8)
    assert verdict["saturation_gate"] is True
    assert verdict["saturated_fraction"] > uss.MAX_SATURATED_FRACTION
    assert verdict["verdict"] in ("ambiguous", "incompatible")
    assert not any(d["resolved"]
                   for d in verdict["dimensions"].values())
    assert "WRONG" not in uss._judge(PREMULTIPLIED, verdict).values()


def test_invalid_observation_raises():
    with pytest.raises(uss.UnifiedSpatialError):
        uss.classify_by_transform({"identity": {}})


def test_photo_session_with_provenance():
    image = um.render_observed_image(*BLEND_SRGB, size=512)
    # Gradiente de luz sobre a foto: fator cresce da esquerda p/ direita.
    width, height = image.size
    gradient = Image.linear_gradient("L").resize((width, height))
    shaded = Image.composite(
        image, Image.new("RGB", image.size, (40, 40, 40)),
        gradient.point(lambda v: 120 + v // 2))
    quad = perspective_sampling.QUADS["perspective_trapezoid"]
    photo = perspective_sampling._warp(shaded, quad)
    session = uss.evaluate_photo(photo, quad, PROVENANCE)
    assert session["verdict"] == "ready_for_review"
    assert session["native_ready"] is False
    blocked = uss.evaluate_photo(photo, quad, {})
    assert blocked["verdict"] == "blocked_provenance"


def test_local_factor_composes_multiplicatively_with_spatial():
    # Regressão 20/12/2026 (14:53): a sombra local escurece a luz
    # que já varia pelo gradiente/radial — fator espacial ×
    # (1 − s·w), não espacial − s·w. O modelo aditivo deixava
    # resíduo sistemático com os dois juntos (oráculo combinado
    # com margem de alfa 5,80, abaixo do portão 6).
    positions = [(0.4, -0.3), (-0.2, 0.45)]
    local_w = [0.8, 0.25]
    factors = uss._factors(positions, 0.4, -0.3, 0.5, local_w, 0.7)
    for (x, y), w, factor in zip(positions, local_w, factors,
                                 strict=True):
        spatial = 1.0 + 0.4 * x - 0.3 * y - 0.5 * (x * x + y * y)
        assert factor == pytest.approx(spatial * (1.0 - 0.7 * w))
    # A regressão linearizada em torno dos parâmetros verdadeiros
    # os recupera exatamente de uma observação construída com o
    # fator multiplicativo (consistência da linearização).
    positions = uss._positions("identity")
    local_w = uss._local_weights(positions, (-0.25, 0.2), 0.2)
    composite = [[100.0 + 3.0 * i + 17.0 * c
                  for i in range(len(positions))] for c in range(3)]
    offsets = [2.0, -1.0, 0.5]
    true = [0.4, -0.3, 0.5, 0.7, 12.0]
    factors = uss._factors(positions, true[0], true[1], true[2],
                           local_w, true[3])
    observed = [[factors[i] * composite[c][i] + offsets[c]
                 + true[4] * local_w[i] for c in range(3)]
                for i in range(len(positions))]
    solved = uss._solve_gradient(composite, offsets, observed,
                                 positions, radial=True,
                                 local_w=local_w, current=true)
    # Vetor de 10 parâmetros desde a borda de sombra (21/12/2026);
    # sem segundo termo local, dobra nem borda, os últimos são zero.
    assert solved == pytest.approx(true + [0.0] * 5,
                                   abs=1e-6)


def test_dual_local_terms_compose_and_linearization_recovers():
    # Regressão 20/12/2026 (16:53): sombra de dobra e ponto quente
    # do flash coexistem — dois termos locais compondo
    # multiplicativamente entre si e com o espacial. Com um termo
    # só o oráculo em qualquer centro verdadeiro ficava em RMSE
    # 16-18; a linearização em torno dos parâmetros verdadeiros
    # (10 parâmetros com dobra e borda zeradas) os recupera exatamente.
    positions = uss._positions("identity")
    local_w = uss._local_weights(positions, (-0.3, 0.3), 0.2)
    local_w2 = uss._local_weights(positions, (0.3, -0.3), 0.2)
    composite = [[100.0 + 3.0 * i + 17.0 * c
                  for i in range(len(positions))] for c in range(3)]
    offsets = [2.0, -1.0, 0.5]
    true = [0.2, -0.1, 0.3, 0.7, 5.0, 0.05, 80.0]
    factors = uss._factors(positions, true[0], true[1], true[2],
                           local_w, true[3], local_w2, true[5])
    for (x, y), w1, w2, factor in zip(positions, local_w, local_w2,
                                      factors, strict=True):
        spatial = 1.0 + 0.2 * x - 0.1 * y - 0.3 * (x * x + y * y)
        assert factor == pytest.approx(
            spatial * (1.0 - 0.7 * w1) * (1.0 - 0.05 * w2))
    observed = [[factors[i] * composite[c][i] + offsets[c]
                 + true[4] * local_w[i] + true[6] * local_w2[i]
                 for c in range(3)]
                for i in range(len(positions))]
    solved = uss._solve_gradient(composite, offsets, observed,
                                 positions, radial=True,
                                 local_w=local_w, current=true,
                                 local_w2=local_w2)
    assert solved == pytest.approx(true + [0.0] * 3, abs=1e-5)
