"""Gamma da captura no marcador unificado: ajuste conjunto + envelope.

O classificador robusto (``unified_capture_robustness``) ajusta
ganho/offset por canal, mas não gamma — de propósito, pela suspeita
de que gamma imitaria a diferença blend sRGB × blend linear. Medido
neste ciclo, a suspeita era só metade da história:

- sem correção, gamma é o eixo perigoso da captura: gamma 0,5 faz
  ``alpha_blend_srgb`` ser lido como ``alpha_blend_linear`` com
  dimensão resolvida (errada), e gamma 1,8 faz canal direto ser lido
  como ``red_mask_tinted``. Tamanho na tela (até 56 px), blur ≤3,
  JPEG ≥8 e ruído σ≤30, isolados, não quebram nada;
- mas o ajuste **conjunto** (gamma × 560 combinações) resolve: o
  gamma atua sobre os 22 patches, inclusive cantos/canais opacos, e
  ganho/offset afim não o absorve por inteiro. ``blend_srgb`` sob
  gamma 0,65 ajusta como ``blend_linear`` com RMSE ≈9 sem correção,
  e como ``blend_srgb`` com RMSE ≈0 corrigido — o mínimo global
  sobre a grade de gamma é a verdade, com folga ≥5 RMSE para a
  grade vizinha nos casos do arnês.

Este módulo implementa a classificação conjunta: grade logarítmica
de gamma (0,50–1,65), correção inversa das cores amostradas,
classificação robusta em cada ponto, penalidade pequena por
``|ln gamma|`` (não inventar gamma em captura limpa) e refinamento
local. Também mede o envelope de degradação da foto (tamanho, blur,
JPEG, ruído, gamma) com o classificador conjunto, contando
resolvido-correto / família / não-resolvido / **errado** por
dimensão — errado resolvido é o único resultado inaceitável.

Evidência da ferramenta: D (local, sintética). Hipóteses seguem E;
``native_ready=false``. Alvo: PPSA38500, 01.002.002, FW 13.60,
entrada 1019, controle 674 intacto, arte sintética.
"""

from __future__ import annotations

import argparse
import io
import json
import math
import random

from PIL import Image, ImageFilter

from . import unified_capture_robustness as ucr
from . import unified_marker as um
from . import uv_orientation

# Grade em ln(gamma): 0,50–1,65 em passos de 0,1 (≈10% por passo).
LOG_GAMMA_GRID = tuple(round(-0.7 + 0.1 * i, 10) for i in range(13))
GAMMA_PENALTY = 2.0        # RMSE por e-fold de gamma assumido
REFINE_STEPS = (0.05, 0.025)


class UnifiedGammaError(ValueError):
    """Observação/gamma inválidos para o ajuste conjunto."""


def _check(condition, message):
    if not condition:
        raise UnifiedGammaError(message)


def apply_gamma(observed_by_transform, gamma: float):
    """Aplica gamma de captura às cores amostradas (sintético)."""
    _check(gamma > 0, f"Gamma deve ser positivo: {gamma}")
    return {
        transform: {
            group: {
                name: [255.0 * (c / 255.0) ** gamma for c in rgb]
                for name, rgb in patches.items()
            }
            for group, patches in observed.items()
        }
        for transform, observed in observed_by_transform.items()
    }


def _score_at(observed_by_transform, log_gamma: float) -> dict:
    gamma = math.exp(log_gamma)
    corrected = apply_gamma(observed_by_transform, 1.0 / gamma)
    verdict = ucr.classify_by_transform(corrected)
    score = verdict["best"]["rmse"] + GAMMA_PENALTY * abs(log_gamma)
    return {"log_gamma": log_gamma, "gamma": gamma,
            "score": round(score, 3), "verdict": verdict}


def classify_by_transform_gamma(observed_by_transform) -> dict:
    """560 combinações × grade de gamma; devolve o mínimo conjunto.

    O veredito por dimensão vem da classificação no gamma vencedor;
    ``gamma_margin`` é a folga de score para o melhor ponto da grade
    cuja alfa resolvida difere (None se nenhum difere) — mede quanto
    a leitura do alfa depende do gamma assumido.
    """
    evaluated = [_score_at(observed_by_transform, lg)
                 for lg in LOG_GAMMA_GRID]
    best = min(evaluated, key=lambda row: row["score"])
    for step in REFINE_STEPS:
        for delta in (-step, step):
            candidate = _score_at(observed_by_transform,
                                  best["log_gamma"] + delta)
            evaluated.append(candidate)
            if candidate["score"] < best["score"]:
                best = candidate
    verdict = best["verdict"]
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
        "method": "per_channel_affine+gamma_grid",
        "evidence": "D",
        "native_ready": False,
        "note": ("Hipóteses seguem E: classificar não eleva evidência "
                 "sem a fonte registrada da observação. Gamma é "
                 "ajustado em grade com penalidade; tone mapping "
                 "local (não-gamma) segue fora do modelo."),
    }


def classify_photo(image, quad) -> dict:
    """Amostragem em perspectiva + classificação conjunta com gamma."""
    observed = {t: um.sample_unified(image, quad, t)
                for t in uv_orientation.TRANSFORMS}
    result = classify_by_transform_gamma(observed)
    result["method"] = "perspective_per_channel_affine+gamma_grid"
    return result


# --- Envelope de degradação da foto ---------------------------------------

def _judge(case, verdict) -> dict:
    """ok / family-ok / unresolved / WRONG por dimensão."""
    truth = dict(zip(("transform", "channel", "alpha"), case,
                     strict=True))
    out = {}
    for name, expected in truth.items():
        dimension = verdict["dimensions"][name]
        if not dimension["resolved"]:
            out[name] = "unresolved"
        elif dimension["value"] == expected:
            out[name] = "ok"
        else:
            out[name] = "WRONG"
    if verdict["channel_family_ambiguity"]:
        family = ucr.CHANNEL_FAMILIES[verdict["channel_family"]]
        out["channel"] = ("family-ok" if truth["channel"] in family
                          else "WRONG")
    return out


def _degrade_image(image, *, blur=0.0, jpeg=None, noise=0.0, gamma=1.0,
                   seed=7):
    if gamma != 1.0:
        lut = [min(255, round(255 * (i / 255) ** gamma))
               for i in range(256)] * 3
        image = image.point(lut)
    if blur:
        image = image.filter(ImageFilter.GaussianBlur(blur))
    if noise:
        rng = random.Random(seed)
        pixels = image.load()
        width, height = image.size
        noisy = Image.new("RGB", (width, height))
        out = noisy.load()
        for y in range(height):
            for x in range(width):
                out[x, y] = tuple(
                    max(0, min(255, round(c + rng.gauss(0, noise))))
                    for c in pixels[x, y])
        image = noisy
    if jpeg is not None:
        buffer = io.BytesIO()
        image.save(buffer, "JPEG", quality=jpeg)
        buffer.seek(0)
        image = Image.open(buffer).convert("RGB")
    return image


# Cenários do envelope: (nome, tamanho da estampa na foto em px, kwargs).
ENVELOPE_SCENARIOS = (
    ("limpa_256", 256, {}),
    ("pequena_96", 96, {}),
    ("pequena_64", 64, {}),
    ("blur3_128", 128, {"blur": 3.0}),
    ("jpeg15_128", 128, {"jpeg": 15}),
    ("ruido20_128", 128, {"noise": 20.0}),
    ("gamma0.65_128", 128, {"gamma": 0.65}),
    ("gamma0.5_128", 128, {"gamma": 0.5}),
    ("gamma1.4_128", 128, {"gamma": 1.4}),
    ("combinada_96", 96, {"gamma": 0.8, "blur": 1.5, "jpeg": 30,
                          "noise": 8.0}),
)


def envelope_report(cases=ucr.HARNESS_CASES,
                    scenarios=ENVELOPE_SCENARIOS) -> dict:
    """Envelope medido: por cenário, contagens por dimensão."""
    rows = []
    for name, size, kwargs in scenarios:
        quad = [(0, 0), (size - 1, 0), (size - 1, size - 1),
                (0, size - 1)]
        counts = {dimension: {} for dimension
                  in ("transform", "channel", "alpha")}
        gammas = []
        for case in cases:
            image = um.render_observed_image(*case, size=512).resize(
                (size, size), Image.BOX)
            image = _degrade_image(image, **kwargs)
            result = classify_photo(image, quad)
            gammas.append(result["gamma_estimate"])
            judged = _judge(case, result["classification"])
            for dimension, outcome in judged.items():
                counts[dimension][outcome] = (
                    counts[dimension].get(outcome, 0) + 1)
        rows.append({
            "scenario": name,
            "size_px": size,
            "degradation": kwargs,
            "cases": len(cases),
            "counts": counts,
            "gamma_estimate_range": [min(gammas), max(gammas)],
        })
    return {
        "target": um.TARGET,
        "control_entry_untouched": 674,
        "rows": rows,
        "evidence": "D",
        "native_ready": False,
    }


def to_markdown(report=None) -> str:
    report = report or envelope_report()
    lines = [
        "# Marcador unificado: gamma conjunto e envelope de degradação",
        "",
        "Classificador conjunto (gamma em grade × 560 combinações,",
        "ganho/offset por canal) sobre foto sintética do marcador",
        "unificado. Contagens por dimensão nos 7 casos do arnês:",
        "`ok` resolvido correto, `family-ok` ambíguo só dentro da",
        "família de canal, `unresolved` recusa honesta, `WRONG`",
        "resolvido errado (inaceitável). Evidência D; hipóteses E;",
        "`native_ready=false`; controle 674 intacto.",
        "",
        ("| Cenário | Estampa | Transformação | Canal | Alfa |"
         " Gamma estimado |"),
        "|---|---|---|---|---|---|",
    ]
    for row in report["rows"]:
        cells = []
        for dimension in ("transform", "channel", "alpha"):
            counts = row["counts"][dimension]
            cells.append(", ".join(
                f"{outcome} {counts[outcome]}"
                for outcome in ("ok", "family-ok", "unresolved",
                                "WRONG") if outcome in counts))
        low, high = row["gamma_estimate_range"]
        lines.append(
            f"| {row['scenario']} | {row['size_px']}px | {cells[0]}"
            f" | {cells[1]} | {cells[2]} | {low:.2f}–{high:.2f} |")
    lines += [
        "",
        "Leitura: tamanho/blur/JPEG/ruído isolados não quebram a",
        "classificação conjunta; gamma sem correção era o eixo que",
        "produzia leitura errada resolvida (blend sRGB → linear a",
        "gamma 0,5) e o ajuste conjunto o recupera. Tone mapping",
        "local de foto de celular não é gamma puro: captura de tela",
        "ou foto sem HDR segue preferível, e o veredito continua",
        "exigindo proveniência e revisão humana.",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--markdown", action="store_true",
                        help="imprime o documento do envelope")
    args = parser.parse_args()
    report = envelope_report()
    if args.markdown:
        print(to_markdown(report))
    else:
        print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
