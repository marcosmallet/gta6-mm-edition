"""Luz local do marcador unificado: brilho especular e sombra local.

Gradiente + radial modelam luz suave sobre a peça inteira, mas uma
foto real também tem luz **localizada**: o ponto quente do flash
(brilho especular aditivo, igual nos canais) e a sombra de uma dobra
ou da mão (escurecimento multiplicativo local). Medido neste ciclo
(arnês sintético, blob gaussiano σ=0,25 nas coordenadas do
quadrilátero): brilho de amplitude 40 já deixa o alfa sem resolução
em 2 de 7 casos no classificador radial, amplitude 80 em 4 de 7
(transformação em 2 de 7), e sombra local de 70% fora do centro em
5 de 7 — sem WRONG, mas sem leitura.

Mascarar os patches de maior resíduo foi medido e **rejeitado**:
remover 3–6 patches destrói justamente os discriminantes de alfa e
produz alfa resolvido-errado (WRONG em até 2 de 7). Em vez disso o
ajuste espacial ganha o termo gaussiano compartilhado
``w = exp(−d²/2σ²)`` com dois coeficientes: sombra multiplicativa
``−s·w`` sobre o compósito e brilho aditivo ``A·w`` (A ≥ 0), com
penalidade por ``s² + (A/60)²`` e os mesmos portões. O centro é
procurado em grade grosseira (3×3, σ=0,2) com refino local — o
centroide do campo de resíduos foi medido e falha quando a primeira
passagem já escolhe a combinação errada; o resgate só é tentado
quando o RMSE da
primeira passagem passa de 8 e só é aceito se o RMSE cair a no
máximo 60% do original com termo local significativo — caso
contrário vale o veredito radial, com a tentativa registrada.

Evidência da ferramenta: D (local, sintética). Hipóteses seguem E;
``native_ready=false``. Alvo: PPSA38500, 01.002.002, FW 13.60,
entrada 1019, controle 674 intacto, arte sintética.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import statistics

from . import observation_session, uv_orientation
from . import unified_capture_robustness as ucr
from . import unified_marker as um
from . import unified_spatial_shading as uss

RESCUE_MIN_RMSE = 5.0        # abaixo disso a foto já está legível
RESCUE_MAX_RATIO = 0.6      # RMSE do resgate ≤ 55% do original
MIN_LOCAL_SHADOW = 0.05      # |s| mínimo para o termo ser real
MIN_LOCAL_AMP = 8.0          # A mínimo (0–255) idem


class UnifiedLocalLightError(ValueError):
    """Observação/degradação inválida para a luz local."""


def _check(condition, message):
    if not condition:
        raise UnifiedLocalLightError(message)


def degrade_local(observed_by_transform, amp=0.0, shadow=0.0,
                  center=(0.0, 0.0), sigma=0.25, noise=0.0, seed=1):
    """Degradação sintética: blob gaussiano de brilho e/ou sombra.

    ``amp`` soma brilho especular (igual nos canais) e ``shadow``
    multiplica por ``1 − shadow·w``, nas coordenadas físicas do
    quadrilátero, com recorte 0–255 como numa captura.
    """
    _check(isinstance(observed_by_transform, dict)
           and set(observed_by_transform)
           == set(uv_orientation.TRANSFORMS),
           "Observação deve trazer as 8 transformações candidatas.")
    _check(0.0 <= amp <= 200.0 and 0.0 <= shadow <= 0.95
           and 0.05 <= sigma <= 0.6,
           "amp/shadow/sigma fora do modelo de luz local.")
    rng = random.Random(seed)
    result = {}
    for transform, observed in observed_by_transform.items():
        weights = uss._local_weights(uss._positions(transform),
                                     center, sigma)
        result[transform] = {}
        index = 0
        for group, patches in observed.items():
            result[transform][group] = {}
            for name, rgb in patches.items():
                w = weights[index]
                index += 1
                values = []
                for value in rgb:
                    degraded = value * (1.0 - shadow * w) + amp * w
                    if noise:
                        degraded += rng.gauss(0.0, noise)
                    values.append(min(255.0, max(0.0, degraded)))
                result[transform][group][name] = values
    return result


def _patch_residuals(observed_by_transform, verdict):
    """RMSE por patch da melhor combinação (modelo radial)."""
    best, fit = verdict["best"], verdict["fit"]
    flat = um._validate_observed(
        observed_by_transform[best["transform"]])
    positions = uss._positions(best["transform"])
    gx, gy = fit["gradient"]
    local_w = (uss._local_weights(positions, fit["local_center"],
                                  fit["local_sigma"])
               if fit.get("local_center") else None)
    local_w2 = (uss._local_weights(positions, fit["local2_center"],
                                   fit["local2_sigma"])
                if fit.get("local2_center") else None)
    factors = uss._factors(positions, gx, gy, fit["radial_k"],
                           local_w, fit.get("local_shadow", 0.0),
                           local_w2, fit.get("local2_shadow", 0.0))
    base = tuple(fit["fitted_base"] or (225.0, 228.0, 230.0))
    residuals = []
    for i, (_group, _name, _box, rgba) in enumerate(um.REGIONS):
        unit = um.predict(rgba, best["channel"], best["alpha"],
                          base, 1.0)
        predicted = [factors[i] * fit["gains"][c] * unit[c]
                     + fit["offsets"][c]
                     + (fit.get("local_amp", 0.0) * local_w[i]
                        if local_w else 0.0)
                     + (fit.get("local2_amp", 0.0) * local_w2[i]
                        if local_w2 else 0.0)
                     for c in range(3)]
        residuals.append(math.sqrt(
            sum((predicted[c] - flat[i][c]) ** 2 for c in range(3))
            / 3))
    return residuals


def estimate_center(observed_by_transform, verdict):
    """Centro/σ do blob pelo centroide do excesso de resíduo."""
    residuals = _patch_residuals(observed_by_transform, verdict)
    positions = uss._positions(verdict["best"]["transform"])
    median = statistics.median(residuals)
    excess = [max(0.0, r - median) for r in residuals]
    total = sum(excess)
    if total <= 1e-9:
        return (0.0, 0.0), 0.25
    cx = sum(e * x for e, (x, _y) in zip(excess, positions,
                                         strict=True)) / total
    cy = sum(e * y for e, (_x, y) in zip(excess, positions,
                                         strict=True)) / total
    variance = sum(e * ((x - cx) ** 2 + (y - cy) ** 2)
                   for e, (x, y) in zip(excess, positions,
                                        strict=True)) / total
    sigma = min(0.45, max(0.1, math.sqrt(variance / 2)))
    def clamp(value):
        return max(-0.6, min(0.6, value))
    return (round(clamp(cx), 3), round(clamp(cy), 3)), round(sigma, 3)


def classify_by_transform(observed_by_transform) -> dict:
    """Radial + resgate de luz local quando a foto não está legível."""
    first = uss.classify_by_transform(observed_by_transform,
                                      radial=True)
    attempt = {"attempted": False,
               "first_rmse": first["best"]["rmse"]}
    if first["best"]["rmse"] <= RESCUE_MIN_RMSE:
        first["local_light"] = attempt
        return first
    est_center, est_sigma = estimate_center(observed_by_transform,
                                            first)
    candidates = [(est_center, est_sigma)]
    candidates += [((x, y), 0.2) for x in (-0.3, 0.0, 0.3)
                   for y in (-0.3, 0.0, 0.3)]
    tried = []
    for center, sigma in candidates:
        verdict = uss.classify_by_transform(
            observed_by_transform, radial=True,
            local_center=center, local_sigma=sigma)
        tried.append((verdict["best"]["rmse"], center, sigma, verdict))
    tried.sort(key=lambda item: item[0])
    _rmse, (bx, by), bsigma, _v = tried[0]
    for dx, dy in ((0.15, 0.0), (-0.15, 0.0), (0.0, 0.15),
                   (0.0, -0.15), (0.15, 0.15), (0.15, -0.15),
                   (-0.15, 0.15), (-0.15, -0.15)):
        center = (round(max(-0.6, min(0.6, bx + dx)), 3),
                  round(max(-0.6, min(0.6, by + dy)), 3))
        verdict = uss.classify_by_transform(
            observed_by_transform, radial=True,
            local_center=center, local_sigma=bsigma)
        tried.append((verdict["best"]["rmse"], center, bsigma,
                      verdict))
    for sigma in (0.14, 0.28):
        if sigma == bsigma:
            continue
        verdict = uss.classify_by_transform(
            observed_by_transform, radial=True,
            local_center=(bx, by), local_sigma=sigma)
        tried.append((verdict["best"]["rmse"], (bx, by), sigma,
                      verdict))
    tried.sort(key=lambda item: item[0])
    _rmse, center, sigma, rescued = tried[0]
    fit = rescued["fit"]
    significant = (abs(fit["local_shadow"]) >= MIN_LOCAL_SHADOW
                   or fit["local_amp"] >= MIN_LOCAL_AMP)
    accepted = (significant
                and rescued["best"]["rmse"]
                <= RESCUE_MAX_RATIO * first["best"]["rmse"])
    attempt.update({
        "attempted": True,
        "estimated_center": list(center),
        "estimated_sigma": sigma,
        "centers_tried": len(tried),
        "rescued_rmse": rescued["best"]["rmse"],
        "local_shadow": fit["local_shadow"],
        "local_amp": fit["local_amp"],
        "accepted": accepted,
    })
    verdict = rescued if accepted else first
    verdict["local_light"] = attempt
    return verdict


def classify_photo(image, quad) -> dict:
    """Amostragem em perspectiva + radial com resgate de luz local."""
    observed = {t: um.sample_unified(image, quad, t)
                for t in uv_orientation.TRANSFORMS}
    verdict = classify_by_transform(observed)
    verdict["method"] = "perspective_radial_local_light"
    return verdict


def evaluate_photo(image, quad, provenance) -> dict:
    """Sessão de uma foto só, robusta a luz local, c/ proveniência."""
    problems = observation_session.validate_provenance(provenance)
    verdict = classify_photo(image, quad)
    if problems:
        session_verdict = "blocked_provenance"
    elif verdict["verdict"] == "incompatible":
        session_verdict = "incompatible"
    elif (verdict["dimensions"]["transform"]["resolved"]
          and verdict["dimensions"]["alpha"]["resolved"]
          and (verdict["dimensions"]["channel"]["resolved"]
               or verdict["channel_family_ambiguity"])):
        session_verdict = "ready_for_review"
    else:
        session_verdict = "inconclusive"
    return {
        "target": um.TARGET,
        "verdict": session_verdict,
        "provenance_problems": problems,
        "classification": verdict,
        "sampling": {"method": "perspective_median",
                     "quad": [list(point) for point in quad]},
        "evidence": "D",
        "native_ready": False,
        "note": ("Nenhum veredito eleva evidência sem fonte registrada "
                 "e revisão humana."),
    }


HARNESS_SCENARIOS = {
    "limpo": {},
    "brilho_40": {"amp": 40.0},
    "brilho_80_fora_centro": {"amp": 80.0, "center": (0.3, -0.2),
                              "sigma": 0.18},
    "sombra_0.7_fora_centro": {"shadow": 0.7,
                               "center": (-0.25, 0.2), "sigma": 0.2},
    "brilho_60_ruido": {"amp": 60.0, "noise": 3.0, "seed": 5},
}


def local_light_report() -> dict:
    """Arnês: luz local × só-radial, mesmos casos/cenários."""
    scenarios = {}
    for name, kwargs in HARNESS_SCENARIOS.items():
        local_rows, radial_rows, accepted = [], [], 0
        for truth in ucr.HARNESS_CASES:
            observed = degrade_local(
                um.simulate_by_transform(*truth), **kwargs)
            verdict = classify_by_transform(observed)
            local_rows.append(uss._judge(truth, verdict))
            accepted += bool(verdict["local_light"].get("accepted"))
            radial_rows.append(uss._judge(
                truth, uss.classify_by_transform(observed,
                                                 radial=True)))
        scenarios[name] = {
            "local": uss._counts(local_rows),
            "radial_only": uss._counts(radial_rows),
            "rescues_accepted": accepted,
        }
    return {
        "target": um.TARGET,
        "cases": len(ucr.HARNESS_CASES),
        "scenarios": scenarios,
        "evidence": "D",
        "native_ready": False,
    }


def to_markdown(report=None) -> str:
    report = report or local_light_report()
    lines = [
        "# Marcador unificado: luz local (brilho/sombra)",
        "",
        ("Evidência D (ferramenta local, arte sintética). Gradiente "
         "+ radial modelam luz suave, mas a foto também tem luz "
         "localizada: ponto quente do flash e sombra de dobra/mão. "
         "`backend/unified_local_light.py` procura o centro do blob "
         "em grade grosseira com refino e refaz o "
         "ajuste com o termo gaussiano compartilhado (sombra "
         "multiplicativa `−s·w` + brilho aditivo `A·w`, penalidade "
         "por `s² + (A/60)²`); o resgate só é tentado com RMSE "
         "inicial > 5 e só aceito se o RMSE cair a ≤60% com termo "
         "local significativo. Mascarar patches de maior resíduo "
         "foi medido e rejeitado (alfa WRONG em até 2 de 7). "
         "Hipóteses seguem E; `native_ready=false`; alvo PPSA38500, "
         "01.002.002, FW 13.60, entrada 1019, controle 674 intacto."),
        "",
        (f"Arnês sintético: {report['cases']} combinações "
         "representativas por cenário; contagens por dimensão "
         "(`ok` resolvido correto, `family-ok` ambíguo só na "
         "família, `unresolved` recusa honesta, `WRONG` resolvido "
         "errado), na ordem transformação/canal/alfa."),
        "",
        ("| Cenário | Com luz local T/C/A | Só radial T/C/A | "
         "Resgates |"),
        "|---|---|---|---|",
    ]
    for name, data in report["scenarios"].items():
        local = " / ".join(uss._format_counts(data["local"]))
        radial = " / ".join(uss._format_counts(data["radial_only"]))
        lines.append(
            f"| {name} | {local} | {radial} | "
            f"{data['rescues_accepted']} |")
    lines += [
        "",
        ("Leitura registrada no relatório do ciclo em "
         "`docs/MUSE_PROGRESS.md`. Nenhuma dimensão é elevada sem "
         "a fonte registrada da observação."),
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--markdown", action="store_true",
                        help="imprime o documento do arnês de luz local")
    args = parser.parse_args()
    report = local_light_report()
    if args.markdown:
        print(to_markdown(report))
    else:
        print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
