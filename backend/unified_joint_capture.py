"""Captura conjunta do marcador unificado: gamma + gradiente + WB.

Os módulos anteriores tratam um eixo de degradação por vez:
``unified_gamma`` ajusta gamma + ganho/offset por canal supondo
captura uniforme, e ``unified_spatial_shading`` ajusta gradiente
espacial + ganho/offset supondo gamma 1. Uma foto real tem os dois
ao mesmo tempo (tone mapping da câmera sobre um torso curvo).
Medido neste ciclo (arnês sintético, 7 casos representativos):

- gamma 0,5 + gradiente 0,4: o classificador espacial resolve o
  alfa **errado** (``alpha_blend_srgb``/pré-multiplicado lidos como
  ``alpha_blend_linear``) em 3 de 7 casos, e o de gamma em 2 de 7 —
  o gradiente não modelado desloca o gamma estimado o bastante
  para trocar a hipótese de alfa;
- gamma 0,65 + gradiente 0,8 + balanço de branco + ruído: o de
  gamma resolve alfa errado em 1 de 7 e o espacial não resolve
  alfa em 5 de 7;
- gamma 1,4 + gradiente 0,4: nenhum errado, mas alfa/canal ficam
  sem resolução em parte dos casos nos dois.

Este módulo ajusta os três eixos juntos: grade logarítmica de
gamma (a mesma de ``unified_gamma``, com penalidade por
``|ln gamma|`` e refinamento local) com o classificador espacial
completo (560 combinações, gradiente compartilhado, ganho/offset
por canal) em cada ponto. O mínimo global do score conjunto é a
leitura; ``gamma_margin_alpha`` mede a folga para o melhor ponto
cuja alfa resolvida difere.

Portão de saturação: a fração saturada é medida na observação
**original** (antes da correção inversa de gamma, que rebaixaria
valores recortados em 254–255) e, acima de 10%, rebaixa o veredito
para ``ambiguous`` sem dimensão resolvida, como no módulo espacial.

Custo: ~17 classificações espaciais por foto (dezenas de segundos
em Python puro) — aceitável para uma sessão de observação única,
não para tempo real. O arnês completo vive no relatório
(``docs/UNIFIED_JOINT_CAPTURE.md``), não na suíte de testes.

Evidência da ferramenta: D (local, sintética). Hipóteses seguem E;
``native_ready=false``. Alvo: PPSA38500, 01.002.002, FW 13.60,
entrada 1019, controle 674 intacto, arte sintética.
"""

from __future__ import annotations

import argparse
import json
import math

from . import observation_session, uv_orientation
from . import unified_capture_robustness as ucr
from . import unified_gamma as ug
from . import unified_marker as um
from . import unified_spatial_shading as uss

GAMMA_PENALTY = ug.GAMMA_PENALTY
LOG_GAMMA_GRID = ug.LOG_GAMMA_GRID
REFINE_STEPS = ug.REFINE_STEPS


class UnifiedJointError(ValueError):
    """Observação inválida para o classificador conjunto."""


def _check(condition, message):
    if not condition:
        raise UnifiedJointError(message)


def degrade_joint(observed_by_transform, gamma=1.0, **spatial_kwargs):
    """Degradação sintética: gradiente/WB/ruído e depois gamma.

    A ordem segue a captura: a luz (gradiente, balanço) atua sobre a
    peça e o tone mapping da câmera aplica o gamma por último, com
    recorte 0–255 já no passo espacial.
    """
    _check(gamma > 0, f"Gamma deve ser positivo: {gamma}")
    shaded = uss.degrade_spatial(observed_by_transform, **spatial_kwargs)
    return ug.apply_gamma(shaded, gamma)


def _original_saturated_fraction(observed_by_transform, transform):
    flat = um._validate_observed(observed_by_transform[transform])
    values = [c for rgb in flat for c in rgb]
    return (sum(1 for c in values if c >= uss.SATURATION_LEVEL)
            / len(values))


def _apply_saturation_gate(verdict, observed_by_transform):
    """Rebaixa por saturação da observação original, não corrigida."""
    fraction = _original_saturated_fraction(
        observed_by_transform, verdict["best"]["transform"])
    verdict["saturated_fraction_original"] = round(fraction, 3)
    if fraction <= uss.MAX_SATURATED_FRACTION:
        return verdict
    verdict["saturation_gate"] = True
    if verdict["verdict"] == "classified":
        verdict["verdict"] = "ambiguous"
        verdict["combination"] = None
    for dimension in verdict["dimensions"].values():
        dimension["resolved"] = False
    verdict["channel_family_ambiguity"] = False
    verdict["channel_family"] = None
    return verdict


def _score_at(observed_by_transform, log_gamma: float,
              radial=False) -> dict:
    gamma = math.exp(log_gamma)
    corrected = ug.apply_gamma(observed_by_transform, 1.0 / gamma)
    verdict = uss.classify_by_transform(corrected, radial=radial)
    score = verdict["best"]["rmse"] + GAMMA_PENALTY * abs(log_gamma)
    return {"log_gamma": log_gamma, "gamma": gamma,
            "score": round(score, 3), "verdict": verdict}


def classify_by_transform_joint(observed_by_transform,
                                radial=False) -> dict:
    """560 combinações × grade de gamma, com gradiente espacial.

    O veredito por dimensão vem da classificação espacial no gamma
    vencedor, com o portão de saturação aplicado sobre a observação
    original. ``gamma_margin_alpha`` é a folga de score para o
    melhor ponto da grade cuja alfa resolvida difere (None se
    nenhum difere).
    """
    _check(isinstance(observed_by_transform, dict)
           and set(observed_by_transform)
           == set(uv_orientation.TRANSFORMS),
           "Observação deve trazer as 8 transformações candidatas.")
    evaluated = [_score_at(observed_by_transform, lg, radial)
                 for lg in LOG_GAMMA_GRID]
    best = min(evaluated, key=lambda row: row["score"])
    for step in REFINE_STEPS:
        for delta in (-step, step):
            candidate = _score_at(observed_by_transform,
                                  best["log_gamma"] + delta, radial)
            evaluated.append(candidate)
            if candidate["score"] < best["score"]:
                best = candidate
    verdict = _apply_saturation_gate(best["verdict"],
                                     observed_by_transform)
    alpha_value = verdict["dimensions"]["alpha"]["value"]
    rivals = [row for row in evaluated
              if row["verdict"]["dimensions"]["alpha"]["resolved"]
              and row["verdict"]["dimensions"]["alpha"]["value"]
              != alpha_value]
    gamma_margin = (round(min(row["score"] for row in rivals)
                          - best["score"], 3) if rivals else None)
    return {
        "target": um.TARGET,
        "slot": 4,
        "control_entry_untouched": 674,
        "gamma_estimate": round(best["gamma"], 4),
        "gamma_score": best["score"],
        "gamma_margin_alpha": gamma_margin,
        "classification": verdict,
        "method": ("gamma_grid+spatial_gradient_radial_affine"
                   if radial else
                   "gamma_grid+spatial_gradient_per_channel_affine"),
        "evidence": "D",
        "native_ready": False,
        "note": ("Hipóteses seguem E: classificar não eleva evidência "
                 "sem a fonte registrada da observação. Gamma, "
                 "gradiente espacial e ganho/offset por canal são "
                 "ajustados juntos; saturação da observação "
                 "original acima de 10% rebaixa o veredito. Tone "
                 "mapping local (não-gamma) segue fora do modelo."),
    }


def classify_photo(image, quad, radial=False) -> dict:
    """Amostragem em perspectiva + classificação conjunta completa."""
    observed = {t: um.sample_unified(image, quad, t)
                for t in uv_orientation.TRANSFORMS}
    result = classify_by_transform_joint(observed, radial=radial)
    result["method"] = ("perspective_gamma_grid+spatial_radial"
                        if radial else
                        "perspective_gamma_grid+spatial_gradient")
    return result


def evaluate_photo(image, quad, provenance, radial=False) -> dict:
    """Sessão de uma foto só, conjunta, com proveniência."""
    problems = observation_session.validate_provenance(provenance)
    result = classify_photo(image, quad, radial=radial)
    verdict = result["classification"]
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
        "gamma_estimate": result["gamma_estimate"],
        "gamma_margin_alpha": result["gamma_margin_alpha"],
        "classification": verdict,
        "sampling": {"method": "perspective_median",
                     "quad": [list(point) for point in quad]},
        "evidence": "D",
        "native_ready": False,
        "note": ("Nenhum veredito eleva evidência sem fonte registrada "
                 "e revisão humana."),
    }


HARNESS_SCENARIOS = {
    "gamma_0.5_gradiente_0.4": {
        "gamma": 0.5, "gx": 0.4, "gy": 0.2},
    "gamma_0.65_gradiente_0.8_balanco_ruido": {
        "gamma": 0.65, "gx": 0.8, "gy": -0.5,
        "gains": (1.15, 1.0, 0.82), "offsets": (8.0, -4.0, 10.0),
        "noise": 3.0, "seed": 3},
    "gamma_1.4_gradiente_0.4": {
        "gamma": 1.4, "gx": 0.4, "gy": 0.2},
}


def joint_report() -> dict:
    """Arnês: conjunto × espacial × gamma, mesmos casos/cenários.

    Lento por construção (dezenas de segundos por caso no conjunto);
    é a fonte do documento, não um teste de suíte.
    """
    scenarios = {}
    for name, kwargs in HARNESS_SCENARIOS.items():
        joint_rows, spatial_rows, gamma_rows = [], [], []
        gamma_errors, gradient_errors = [], []
        for truth in ucr.HARNESS_CASES:
            observed = degrade_joint(
                um.simulate_by_transform(*truth), **kwargs)
            result = classify_by_transform_joint(observed)
            verdict = result["classification"]
            joint_rows.append(uss._judge(truth, verdict))
            gamma_errors.append(
                abs(result["gamma_estimate"] - kwargs["gamma"]))
            gx, gy = verdict["fit"]["gradient"]
            gradient_errors.append(max(
                abs(gx - kwargs.get("gx", 0.0)),
                abs(gy - kwargs.get("gy", 0.0))))
            spatial_rows.append(uss._judge(
                truth, uss.classify_by_transform(observed)))
            gamma_rows.append(uss._judge(
                truth,
                ug.classify_by_transform_gamma(observed)
                ["classification"]))
        scenarios[name] = {
            "joint": uss._counts(joint_rows),
            "spatial_only": uss._counts(spatial_rows),
            "gamma_only": uss._counts(gamma_rows),
            "gamma_error_max": round(max(gamma_errors), 3),
            "gradient_error_max": round(max(gradient_errors), 3),
        }
    return {
        "target": um.TARGET,
        "cases": len(ucr.HARNESS_CASES),
        "scenarios": scenarios,
        "evidence": "D",
        "native_ready": False,
    }


def to_markdown(report=None) -> str:
    report = report or joint_report()
    lines = [
        "# Marcador unificado: captura conjunta (gamma + gradiente)",
        "",
        ("Evidência D (ferramenta local, arte sintética). Gamma e "
         "gradiente espacial eram ajustados em módulos separados, "
         "mas uma foto real tem os dois juntos — e combinados eles "
         "quebram os dois classificadores, inclusive com alfa "
         "resolvido errado. `backend/unified_joint_capture.py` "
         "ajusta gamma (grade logarítmica com penalidade), "
         "gradiente espacial compartilhado e ganho/offset por "
         "canal juntos nas 560 combinações, com o portão de "
         "saturação medido na observação original. Hipóteses "
         "seguem E; `native_ready=false`; alvo PPSA38500, "
         "01.002.002, FW 13.60, entrada 1019, controle 674 "
         "intacto."),
        "",
        (f"Arnês sintético: {report['cases']} combinações "
         "representativas por cenário; contagens por dimensão "
         "(`ok` resolvido correto, `family-ok` ambíguo só na "
         "família, `unresolved` recusa honesta, `WRONG` resolvido "
         "errado), na ordem transformação/canal/alfa."),
        "",
        ("| Cenário | Conjunto T/C/A | Só espacial T/C/A | Só gamma "
         "T/C/A | Erro máx. gamma | Erro máx. gradiente |"),
        "|---|---|---|---|---|---|",
    ]
    for name, data in report["scenarios"].items():
        joint = " / ".join(uss._format_counts(data["joint"]))
        spatial = " / ".join(uss._format_counts(data["spatial_only"]))
        gamma = " / ".join(uss._format_counts(data["gamma_only"]))
        lines.append(
            f"| {name} | {joint} | {spatial} | {gamma} | "
            f"{data['gamma_error_max']:.3f} | "
            f"{data['gradient_error_max']:.2f} |")
    lines += [
        "",
        ("Leitura: nenhum dos eixos sozinho basta — sem modelar o "
         "outro, gamma e gradiente se contaminam e o alfa pode ser "
         "resolvido errado, o único resultado inaceitável. O ajuste "
         "conjunto elimina o WRONG em todos os cenários e resolve "
         "transformação e alfa em 7 de 7 nos cenários moderados "
         "(gamma 0,5 e 1,4 com gradiente 0,4; erro de gamma "
         "0,003 a gamma 0,5, mas 0,116 a gamma 1,4 com o layout "
         "azure invertido — veredito certo, parâmetro enviesado). "
         "No cenário forte (gradiente 0,8 + balanço + ruído) o "
         "recorte por saturação enviesa gamma (erro até 0,110) e "
         "a leitura fica parcial — alfa resolvido em 5 de "
         "7, sem WRONG: exposição sem recorte segue requisito. "
         "Canal segue `family-ok` onde a degenerescência direto × "
         "tint / mono já era conhecida. Custo de dezenas de "
         "de segundos por foto em Python puro, aceitável para uma "
         "sessão de observação única. Nenhuma dimensão é elevada "
         "sem a fonte registrada da observação."),
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--markdown", action="store_true",
                        help="imprime o documento do arnês conjunto")
    args = parser.parse_args()
    report = joint_report()
    if args.markdown:
        print(to_markdown(report))
    else:
        print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
