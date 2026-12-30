"""Testes da alternância gamma + luz local do marcador unificado.

Subconjunto deliberado: cada foto resgatada custa ~54 classificações
de 560 combinações (minutos), então o arnês completo vive no
relatório (docs/UNIFIED_JOINT_LOCAL.md), não na suíte.
"""

import pytest

from backend import unified_joint_local as ujl
from backend import unified_marker as um
from backend import unified_spatial_shading as uss

BLEND_SRGB = ("identity", "slot4_direct_rgb", "alpha_blend_srgb")


def test_degrade_joint_local_validates_input():
    with pytest.raises(ujl.UnifiedJointLocalError):
        ujl.degrade_joint_local({}, gamma=0.0)
    with pytest.raises(ValueError):
        ujl.degrade_joint_local(
            um.simulate_by_transform(*BLEND_SRGB), gamma=0.65, amp=999.0)


def test_classify_validates_transforms():
    with pytest.raises(ujl.UnifiedJointLocalError):
        ujl.classify_by_transform_joint_local({})


def test_screen_grid_is_coarse_subset_of_full_grid():
    # Triagem em duas fases (20/12/2026 12:53): a grade
    # grosseira é subconjunto da completa (score grosseiro é
    # teto do completo da mesma semente) com passo 0,3.
    from backend import unified_gamma as ug

    assert set(ujl.SCREEN_LOG_GAMMA_GRID) <= set(ug.LOG_GAMMA_GRID)
    steps = [round(b - a, 10) for a, b in zip(
        ujl.SCREEN_LOG_GAMMA_GRID, ujl.SCREEN_LOG_GAMMA_GRID[1:])]
    assert steps == [0.3] * (len(ujl.SCREEN_LOG_GAMMA_GRID) - 1)


def test_gamma_plus_glare_rescued():
    observed = ujl.degrade_joint_local(
        um.simulate_by_transform(*BLEND_SRGB), gamma=0.65, amp=80.0,
        center=(0.3, -0.2), sigma=0.18)
    result = ujl.classify_by_transform_joint_local(observed)
    assert result["joint_local"]["attempted"] is True
    assert result["joint_local"]["accepted"] is True
    assert result["gamma_estimate"] == pytest.approx(0.65, abs=0.05)
    judged = uss._judge(BLEND_SRGB, result["classification"])
    assert judged["transform"] == "ok"
    assert judged["alpha"] == "ok"
    assert "WRONG" not in judged.values()
    assert result["native_ready"] is False
    assert result["control_entry_untouched"] == 674
    assert result["classification"]["combinations_scored"] == 560


def test_gamma_plus_shadow_rescued_by_retained_candidate():
    # Regressão 19/12/2026: o centro é achado no gamma enviesado,
    # mas o portão intermediário descartava o candidato antes de
    # reestimar gamma; com retenção + refino centro/σ o resgate
    # passa no portão final sem afrouxá-lo.
    observed = ujl.degrade_joint_local(
        um.simulate_by_transform(*BLEND_SRGB), gamma=0.5, shadow=0.7,
        center=(-0.25, 0.2), sigma=0.2)
    result = ujl.classify_by_transform_joint_local(observed)
    attempt = result["joint_local"]
    assert attempt["attempted"] is True
    assert attempt["local_accepted_at_first_gamma"] is False
    assert attempt["candidate_retained"] is True
    assert attempt["accepted"] is True
    assert attempt["refinement"]["center_after"] == [-0.25, 0.2]
    assert result["gamma_estimate"] == pytest.approx(0.5, abs=0.05)
    judged = uss._judge(BLEND_SRGB, result["classification"])
    assert judged["transform"] == "ok"
    # Alfa volta ao valor correto, mas a margem segue abaixo do
    # portão: recusa honesta, nunca WRONG.
    assert judged["alpha"] in ("ok", "unresolved")
    assert "WRONG" not in judged.values()
    assert result["native_ready"] is False
    assert result["control_entry_untouched"] == 674


def test_gamma_plus_shadow_rot90_rescued_by_multi_start():
    # Regressão 20/12/2026: no caso rot90 o centro do estágio 2
    # (0, -0,3, estimado no gamma enviesado do estágio 1) é mínimo
    # local do polimento e o resgate era recusado; a triagem dos
    # quadrantes + polimento da melhor semente resgata sem
    # afrouxar portão algum.
    truth = ("rot90_cw", "perm_grb", "alpha_blend_linear")
    observed = ujl.degrade_joint_local(
        um.simulate_by_transform(*truth), gamma=0.5, shadow=0.7,
        center=(-0.25, 0.2), sigma=0.2)
    result = ujl.classify_by_transform_joint_local(observed)
    attempt = result["joint_local"]
    assert attempt["attempted"] is True
    assert attempt["multi_start"]["chosen_seed"] == [-0.3, 0.3]
    assert attempt["multi_start"]["chosen_accepted"] is True
    assert attempt["accepted"] is True
    assert result["gamma_estimate"] == pytest.approx(0.5, abs=0.1)
    judged = uss._judge(truth, result["classification"])
    assert judged["transform"] == "ok"
    assert judged["alpha"] == "ok"
    assert "WRONG" not in judged.values()
    assert result["native_ready"] is False
    assert result["control_entry_untouched"] == 674


def test_gamma_plus_corner_shadow_rescued_by_not_retained_multi_start():
    # Regressão 20/12/2026: blob estreito no canto (centro
    # (0,45, 0,45), sigma 0,15) com gamma 0,5 — o candidato do
    # estágio 2 nem é retido (centro estimado no quadrante
    # oposto no gamma enviesado) e antes o veredito do estágio 1
    # era devolvido sem triagem. O multi-start com sementes de
    # canto (sigma estreito) resgata sem afrouxar portão algum:
    # as sementes de quadrante pontuam ~14, indistinguíveis.
    observed = ujl.degrade_joint_local(
        um.simulate_by_transform(*BLEND_SRGB), gamma=0.5, shadow=0.7,
        center=(0.45, 0.45), sigma=0.15)
    result = ujl.classify_by_transform_joint_local(observed)
    attempt = result["joint_local"]
    assert attempt["attempted"] is True
    assert attempt["candidate_retained"] is False
    assert attempt["multi_start"]["trigger"] == "candidate_not_retained"
    assert attempt["multi_start"]["chosen_seed"] == [0.45, 0.45]
    assert attempt["multi_start"]["chosen_accepted"] is True
    assert attempt["accepted"] is True
    assert result["gamma_estimate"] == pytest.approx(0.5, abs=0.1)
    judged = uss._judge(BLEND_SRGB, result["classification"])
    assert judged["transform"] == "ok"
    assert judged["alpha"] in ("ok", "unresolved")
    assert "WRONG" not in judged.values()
    assert result["native_ready"] is False
    assert result["control_entry_untouched"] == 674


def test_multi_start_screens_edge_seeds():
    # Regressão 20/12/2026 (06:53): blob estreito no meio da
    # borda (centro (0,45, 0), sigma 0,15) com gamma 0,5 — na
    # grade de gamma a semente de quadrante mais próxima pontua
    # 12,32 e a de canto 13,46, contra 2,31 da semente de borda
    # verdadeira. Sem sementes de borda na triagem, um mínimo
    # local do caminho normal ou uma recusa de retenção com
    # blob de borda não teriam semente capaz de enxergá-lo.
    # first_rmse medido no estágio 1 deste caso: 11,745.
    observed = ujl.degrade_joint_local(
        um.simulate_by_transform(*BLEND_SRGB), gamma=0.5, shadow=0.7,
        center=(0.45, 0.0), sigma=0.15)
    attempt = {}
    run = ujl._multi_start(observed, attempt, first_rmse=11.745)
    screened = {(tuple(row["center"]), row["sigma"]): row["score"]
                for row in attempt["multi_start"]["seeds_screened"]}
    assert len(screened) == 23
    assert screened[((0.45, 0.0), 0.15)] < screened[((0.3, 0.3), 0.2)]
    assert attempt["multi_start"]["chosen_seed"] == [0.45, 0.0]
    assert attempt["multi_start"]["chosen_accepted"] is True
    assert run["accepted"] is True
    assert run["best"]["gamma"] == pytest.approx(0.5, abs=0.1)
    judged = uss._judge(BLEND_SRGB, run["verdict"])
    assert judged["transform"] == "ok"
    assert judged["alpha"] in ("ok", "unresolved")
    assert "WRONG" not in judged.values()


def test_multi_start_screens_wide_periphery_seeds():
    # Regressão 20/12/2026 (08:53): blob difuso no canto (centro
    # (0,45, 0,45), sigma 0,28) com gamma 0,5 — sem sementes
    # largas, a triagem escolhia o canto errado (0,45, -0,45;
    # score 8,22 contra 11,63 da semente estreita do canto
    # verdadeiro) e o resgate era aceito com canal/alfa sem
    # resolução. A semente larga no canto verdadeiro pontua
    # 2,36. first_rmse medido no estágio 1 deste caso: 11,068.
    observed = ujl.degrade_joint_local(
        um.simulate_by_transform(*BLEND_SRGB), gamma=0.5, shadow=0.7,
        center=(0.45, 0.45), sigma=0.28)
    attempt = {}
    run = ujl._multi_start(observed, attempt, first_rmse=11.068,
                           trigger="candidate_not_retained")
    screened = {(tuple(row["center"]), row["sigma"]): row["score"]
                for row in attempt["multi_start"]["seeds_screened"]}
    assert len(screened) == 23
    assert screened[((0.45, 0.45), 0.28)] < screened[((0.45, -0.45), 0.15)]
    assert attempt["multi_start"]["chosen_seed"] == [0.45, 0.45]
    assert attempt["multi_start"]["chosen_sigma"] == 0.28
    assert attempt["multi_start"]["chosen_accepted"] is True
    assert run["accepted"] is True
    assert run["best"]["gamma"] == pytest.approx(0.5, abs=0.1)
    judged = uss._judge(BLEND_SRGB, run["verdict"])
    assert judged["transform"] == "ok"
    assert judged["alpha"] in ("ok", "unresolved")
    assert "WRONG" not in judged.values()


def test_multi_start_screens_center_seeds():
    # Regressão 20/12/2026 (10:53): blob difuso central (centro
    # (0, 0), sigma 0,28) com gamma 0,5 — a triagem não tinha
    # semente central e todas as existentes pontuavam ~13,1-13,4,
    # indistinguíveis do estágio 1 (gamma 1,0, RMSE 13,04),
    # contra 6,31 da semente central sigma 0,2. Sem ela, um
    # mínimo local do caminho normal ou uma recusa de retenção
    # com blob central não teriam semente capaz de enxergá-lo.
    # first_rmse medido no estágio 1 deste caso: 13,039.
    observed = ujl.degrade_joint_local(
        um.simulate_by_transform(*BLEND_SRGB), gamma=0.5, shadow=0.7,
        center=(0.0, 0.0), sigma=0.28)
    attempt = {}
    run = ujl._multi_start(observed, attempt, first_rmse=13.039,
                           trigger="candidate_not_retained")
    screened = {(tuple(row["center"]), row["sigma"]): row["score"]
                for row in attempt["multi_start"]["seeds_screened"]}
    assert len(screened) == 23
    assert screened[((0.0, 0.0), 0.2)] < screened[((0.3, 0.3), 0.2)]
    # Triagem em duas fases (12:53): grade grosseira nas 23,
    # completa só nas finalistas — mesma semente escolhida com
    # menos da metade das ~391 classificações da triagem plena.
    screening = attempt["multi_start"]["screening"]
    assert screening["seeds"] == 23
    assert screening["coarse_points"] == 5
    assert screening["finalists"] >= ujl.SCREEN_FINALISTS
    assert screening["classifications"] < 391 // 2 + 20
    phases = {(tuple(row["center"]), row["sigma"]): row["phase"]
              for row in attempt["multi_start"]["seeds_screened"]}
    assert phases[((0.0, 0.0), 0.2)] == "full"
    assert attempt["multi_start"]["chosen_seed"] == [0.0, 0.0]
    assert attempt["multi_start"]["chosen_accepted"] is True
    assert run["accepted"] is True
    assert run["best"]["gamma"] == pytest.approx(0.5, abs=0.1)
    judged = uss._judge(BLEND_SRGB, run["verdict"])
    assert judged["transform"] == "ok"
    assert judged["alpha"] in ("ok", "unresolved")
    assert "WRONG" not in judged.values()


def test_combined_gradient_radial_shadow_gamma_rescued():
    # Regressão 20/12/2026 (14:53): foto real combina gradiente +
    # radial + sombra local + balanço de branco + gamma + ruído.
    # Com o fator local aditivo (espacial − s·w) o resgate era
    # aceito mas com gamma 0,705 (verdadeiro 0,65) e alfa sem
    # resolução (margem 5,19); o fator multiplicativo
    # espacial × (1 − s·w) recupera gamma e resolve o alfa.
    from backend import unified_capture_robustness as ucr
    from backend import unified_local_light as ull
    from backend import unified_radial_shading as urs

    observed = urs.degrade_radial(
        um.simulate_by_transform(*BLEND_SRGB),
        k=0.5, gx=0.4, gy=-0.3)
    observed = ull.degrade_local(
        observed, shadow=0.7, center=(-0.25, 0.2), sigma=0.2)
    observed = ucr.degrade(
        observed, gains=(1.1, 1.0, 0.9), gamma=0.65, noise=2.0,
        seed=7)
    result = ujl.classify_by_transform_joint_local(observed)
    assert result["joint_local"]["accepted"] is True
    assert result["gamma_estimate"] == pytest.approx(0.65, abs=0.05)
    judged = uss._judge(BLEND_SRGB, result["classification"])
    assert judged["transform"] == "ok"
    assert judged["alpha"] == "ok"
    assert "WRONG" not in judged.values()
    assert result["native_ready"] is False
    assert result["control_entry_untouched"] == 674


def test_shadow_and_highlight_simultaneous_dual_rescue():
    # Regressão 20/12/2026 (16:53): sombra 0,7 em (-0,3, 0,3) +
    # brilho 80 em (0,3, -0,3), sigma 0,2, gamma 0,65 — um termo
    # local só não modela os dois blobs (oráculo de um termo em
    # qualquer centro verdadeiro: RMSE 16-18, alfa sem resolução).
    # O resgate duplo tria o segundo centro com o primeiro fixo e
    # aceita nos mesmos portões finais.
    observed = ujl.degrade_joint_local(
        um.simulate_by_transform(*BLEND_SRGB), gamma=0.65,
        shadow=0.7, center=(-0.3, 0.3), sigma=0.2,
        second_local={"amp": 80.0, "center": (0.3, -0.3),
                      "sigma": 0.2})
    result = ujl.classify_by_transform_joint_local(observed)
    attempt = result["joint_local"]
    assert attempt["dual_local"]["attempted"] is True
    assert attempt["dual_local"]["accepted"] is True
    assert attempt["accepted"] is True
    assert result["gamma_estimate"] == pytest.approx(0.65, abs=0.1)
    judged = uss._judge(BLEND_SRGB, result["classification"])
    assert judged["transform"] == "ok"
    assert judged["alpha"] == "ok"
    assert "WRONG" not in judged.values()
    assert result["native_ready"] is False
    assert result["control_entry_untouched"] == 674
