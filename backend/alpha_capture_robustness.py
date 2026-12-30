"""Robustez de captura do marcador de alfa do slot 4.

O classificador de ``backend/alpha_observation.py`` ajusta um único
sombreamento escalar para os três canais. Medido localmente neste
ciclo: ele já absorve exposição pura (o ajuste escalar a engole), mas
ganhos de balanço de branco por canal — o caso normal de uma foto ou
captura com WB automático, ex.: 1,25/1,0/0,70 — fazem as 7 hipóteses
serem recusadas (``incompatible``/sem classificação), embora a
assinatura do alfa esteja intacta. Gamma e offset com clipping também
derrubam hipóteses isoladas.

Este módulo adiciona a via invariante a ganho por canal, sem elevar
evidência:

- ``classify_per_channel_gain``: ajusta ganho ``u_c`` e base sombreada
  ``v_c`` por canal (``obs = u_c·p·C + q·v_c``; para
  ``alpha_blend_linear``, ganho por canal na alternância). Balanço de
  branco e exposição viram parâmetros do ajuste, não ruído. Mesmos
  portões do classificador cru: ``ambiguous`` se a margem RMSE < 6,
  ``incompatible`` se o melhor RMSE > 20.
- Limite honesto: ganho por canal apaga a assinatura de tinta/base
  (como a calibração fotométrica dos patches RGB) e não corrige
  gamma/offset — sob gamma 0,7 o blend sRGB fica a 0,14 RMSE do blend
  linear e o veredito é ``ambiguous``, nunca uma classificação
  inventada. A via crua segue sendo a primária; esta é fallback.

``degradation_report`` roda o arnês sintético (7 hipóteses × cenários)
comparando via crua e via ganho por canal. Evidência da ferramenta: D
(local, sintética); hipóteses seguem E; ``native_ready=false``. Alvo:
PPSA38500, 01.002.002, FW 13.60, entrada 1019, controle 674 intacto,
arte sintética.
"""

from __future__ import annotations

import argparse
import json
import math
import random

from . import alpha_observation as ao
from .mask_flags import TARGET

MAX_RMSE = ao.MAX_RMSE
MIN_MARGIN = ao.MIN_MARGIN


def _fit_per_channel(hypothesis, observed) -> tuple[float, dict]:
    """Ajusta ganho e base por canal: obs_c = u_c·p·C_c + q·v_c."""
    if hypothesis == "alpha_blend_linear":
        return _fit_blend_linear_per_channel(observed)
    squared = 0.0
    gains, bases = [], []
    for channel in range(3):
        rows = []
        for name, rgb, alpha in ao.PATCHES:
            p, q = ao._weights(hypothesis, alpha)
            rows.append((p * rgb[channel], q, observed[name][channel]))
        sxx = sum(a * a for a, _, _ in rows)
        sxy = sum(a * b for a, b, _ in rows)
        syy = sum(b * b for _, b, _ in rows)
        sxz = sum(a * y for a, _, y in rows)
        syz = sum(b * y for _, b, y in rows)
        det = sxx * syy - sxy * sxy
        if abs(det) < 1e-9:  # direção sem sinal (ex.: q=0 em tudo)
            u = sxz / sxx if sxx else 0.0
            v = 0.0
        else:
            u = (sxz * syy - syz * sxy) / det
            v = (syz * sxx - sxz * sxy) / det
        gains.append(round(u, 4))
        bases.append(round(v / u, 1) if u else None)
        squared += sum((u * a + v * b - y) ** 2 for a, b, y in rows)
    rmse = math.sqrt(squared / (3 * len(ao.PATCHES)))
    return rmse, {"gains": gains, "fitted_base": bases}


def _fit_blend_linear_per_channel(observed) -> tuple[float, dict]:
    """Blend linear com ganho por canal (alternância ganho/base)."""
    base = [225.0, 228.0, 230.0]
    gains = [0.8, 0.8, 0.8]
    for _ in range(30):
        for channel in range(3):
            numerator = denominator = 0.0
            for name, rgb, alpha in ao.PATCHES:
                x = alpha / 255
                unit = ao._srgb_encode(
                    x * ao._srgb_decode(rgb[channel])
                    + (1 - x) * ao._srgb_decode(base[channel]))
                numerator += unit * observed[name][channel]
                denominator += unit * unit
            gains[channel] = numerator / denominator if denominator else 0.0

            def error(candidate, channel=channel):
                total = 0.0
                for name, rgb, alpha in ao.PATCHES:
                    x = alpha / 255
                    predicted = gains[channel] * ao._srgb_encode(
                        x * ao._srgb_decode(rgb[channel])
                        + (1 - x) * ao._srgb_decode(candidate))
                    total += (predicted - observed[name][channel]) ** 2
                return total

            lo, hi = 0.0, 255.0
            for _ in range(60):
                mid1 = lo + (hi - lo) * 0.382
                mid2 = lo + (hi - lo) * 0.618
                if error(mid1) < error(mid2):
                    hi = mid2
                else:
                    lo = mid1
            base[channel] = (lo + hi) / 2
    squared = 0.0
    for name, rgb, alpha in ao.PATCHES:
        x = alpha / 255
        for channel in range(3):
            predicted = gains[channel] * ao._srgb_encode(
                x * ao._srgb_decode(rgb[channel])
                + (1 - x) * ao._srgb_decode(base[channel]))
            squared += (predicted - observed[name][channel]) ** 2
    rmse = math.sqrt(squared / (3 * len(ao.PATCHES)))
    return rmse, {"gains": [round(g, 4) for g in gains],
                  "fitted_base": [round(b, 1) for b in base]}


def classify_per_channel_gain(observed) -> dict:
    """Classifica a semântica do alfa invariante a ganho por canal."""
    clean = ao._validate_observed(observed)
    scores, fits = {}, {}
    for hypothesis in ao.HYPOTHESES:
        scores[hypothesis], fits[hypothesis] = _fit_per_channel(
            hypothesis, clean)
    ranking = sorted(scores.items(), key=lambda item: item[1])
    best, best_rmse = ranking[0]
    margin = ranking[1][1] - best_rmse
    if best_rmse > MAX_RMSE:
        verdict, hypothesis = "incompatible", None
        candidates: list[str] = []
    elif margin < MIN_MARGIN:
        verdict, hypothesis = "ambiguous", None
        candidates = [name for name, rmse in ranking
                      if rmse - best_rmse < MIN_MARGIN]
    else:
        verdict, hypothesis = "classified", best
        candidates = [best]
    return {
        "target": TARGET,
        "slot": 4,
        "method": "per_channel_gain",
        "verdict": verdict,
        "hypothesis": hypothesis,
        "candidates": candidates,
        "rmse": {name: round(rmse, 3) for name, rmse in ranking},
        "margin": round(margin, 3),
        "fit": fits[best],
        "evidence": "D",
        "native_ready": False,
        "note": ("Ganho por canal absorve balanço de branco/exposição e "
                 "apaga a assinatura de tinta/base; hipóteses seguem E "
                 "sem a fonte registrada da observação."),
    }


def _degrade(observed, scenario: str, seed: int = 7) -> dict:
    rng = random.Random(seed)
    out = {}
    for name, values in observed.items():
        degraded = []
        for channel, value in enumerate(values):
            if scenario == "clean":
                new = value
            elif scenario == "exposure_0.5":
                new = value * 0.5
            elif scenario == "white_balance":
                new = value * (1.25, 1.0, 0.70)[channel]
            elif scenario == "white_balance_exposure":
                new = value * (0.75, 0.60, 0.42)[channel]
            elif scenario == "gamma_1.4":
                new = 255 * (value / 255) ** 1.4
            elif scenario == "gamma_0.7":
                new = 255 * (value / 255) ** 0.7
            elif scenario == "offset_30_clip":
                new = value + 30
            elif scenario == "noise_4":
                new = value + rng.gauss(0, 4)
            else:  # pragma: no cover - cenário interno
                raise ValueError(f"Cenário desconhecido: {scenario}")
            degraded.append(min(255.0, max(0.0, new)))
        out[name] = degraded
    return out


SCENARIOS = ("clean", "exposure_0.5", "white_balance",
             "white_balance_exposure", "gamma_1.4", "gamma_0.7",
             "offset_30_clip", "noise_4")


def degradation_report() -> dict:
    """Arnês sintético: via crua × ganho por canal, 7 hipóteses."""
    report = {}
    for scenario in SCENARIOS:
        rows = {}
        for hypothesis in ao.HYPOTHESES:
            observed = _degrade(ao.simulate(hypothesis), scenario)
            raw = ao.classify(observed)
            gain = classify_per_channel_gain(observed)
            rows[hypothesis] = {
                "raw_verdict": raw["verdict"],
                "raw_correct": raw["hypothesis"] == hypothesis,
                "gain_verdict": gain["verdict"],
                "gain_correct": gain["hypothesis"] == hypothesis,
                "gain_margin": gain["margin"],
            }
        report[scenario] = rows
    return report


def to_markdown() -> str:
    report = degradation_report()
    lines = [
        "# Robustez de captura do marcador de alfa (slot 4)",
        "",
        ("O classificador de alfa ajusta um sombreamento escalar único: "
         "absorve exposição pura, mas ganhos de balanço de branco por "
         "canal (1,25/1,0/0,70) fazem as 7 hipóteses serem recusadas. "
         "`backend/alpha_capture_robustness.py` adiciona a via com "
         "ganho por canal (`classify_per_channel_gain`), mesmos portões "
         "(`ambiguous` margem < 6, `incompatible` RMSE > 20), como "
         "fallback opt-in da sessão conjunta "
         "(`alpha_gain_fallback=True`, veredito cru em `alpha_raw`)."),
        "",
        "## Arnês sintético (7 hipóteses por cenário)",
        "",
        ("| Cenário | Via crua corretas | Ganho/canal corretas | "
         "Menor margem (ganho) |"),
        "|---|---|---|---|",
    ]
    for scenario, rows in report.items():
        raw_ok = sum(r["raw_correct"] for r in rows.values())
        gain_ok = sum(r["gain_correct"] for r in rows.values())
        min_margin = min(r["gain_margin"] for r in rows.values())
        lines.append(f"| `{scenario}` | {raw_ok}/7 | {gain_ok}/7 | "
                     f"{min_margin} |")
    lines += [
        "",
        ("Balanço de branco é recuperado exatamente (RMSE ≈ 0, margem "
         "≥ 10 mesmo com exposição 0,6 combinada) e nenhuma hipótese "
         "errada vence em cenário algum. Gamma/offset não são "
         "corrigidos: a margem encolhe e o veredito vira `ambiguous` "
         "(recusa honesta), nunca classificação inventada. Ganho por "
         "canal apaga a assinatura de tinta/base, por isso a via crua "
         "segue primária. Evidência D (local, sintética); hipóteses "
         "seguem E; `native_ready=false`; controle 674 intacto."),
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--markdown", action="store_true",
                        help="imprime docs/ALPHA_CAPTURE_ROBUSTNESS.md")
    args = parser.parse_args()
    if args.markdown:
        print(to_markdown(), end="")
    else:
        print(json.dumps(degradation_report(), indent=2))


if __name__ == "__main__":
    main()
