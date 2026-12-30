"""Calibração fotométrica dos patches R/G/B antes da classificação.

Uma captura real (foto de tela, captura do console ou prévia) não entrega
os patches do slot 4 "puros": exposição, balanço de branco e lift de
preto deslocam cada canal de forma aproximadamente afim
(``observado ≈ ganho_canal × verdadeiro + offset``). O classificador de
``backend/channel_observation.py`` só ajusta um fator escalar de
sombreamento, então uma distorção fotométrica forte empurra o RMSE para
perto (ou além) do limiar de ``incompatible`` mesmo quando a hipótese de
canal está certa — medido localmente: ganhos (1,25; 1,0; 0,70), offset
25 e exposição 0,7 levam a observação direta perfeita a RMSE ≈29
(``incompatible``).

Este módulo usa as âncoras neutras já presentes na grade de marcadores
(``black`` = 0, ``gray128`` = 128, ``white`` = 255) para estimar a
transformação afim por canal e normalizar os 6 patches antes de
classificar. Portões de qualidade recusam calibrar quando as âncoras
não são confiáveis:

- faixa dinâmica insuficiente (``white - black`` pequeno demais);
- branco clipado (canal em 255: o ganho real é desconhecido);
- preto esmagado (todos os canais em 0: o offset real é desconhecido);
- resíduo do ``gray128`` grande após a normalização (suspeita de
  não-linearidade/gamma/tone mapping que o modelo afim não captura).

Limite honesto, registrado no resultado: normalizar por canal **apaga
a assinatura de tinta por canal** — direto e tint da branca, já
inseparáveis com sombreamento livre, continuam inseparáveis (nunca
classificados um contra o outro por esta via). O que a calibração
recupera é a separação das famílias cinza/máscara R/permutações sob
distorção fotométrica. Evidência da ferramenta: D (local, sintética);
``native_ready=false``. Alvo: PPSA38500, 01.002.002, FW 13.60,
entrada 1019, controle 674 intacto, arte sintética.
"""

from __future__ import annotations

import argparse
import json

from . import channel_observation
from .mask_flags import MARKER_PATCHES, TARGET

PATCH_NAMES = tuple(name for name, _ in MARKER_PATCHES)
ANCHORS = ("black", "gray128", "white")
MIN_DYNAMIC_RANGE = 60.0  # white-black mínimo por canal (0-255)
MAX_GRAY_RESIDUAL = 12.0  # |gray128 normalizado - 128| máximo
CLIP_EPSILON = 0.5  # canal >= 255-eps conta como clipado


class PhotometricCalibrationError(ValueError):
    """Observação inválida para calibração."""


def _check(condition, message):
    if not condition:
        raise PhotometricCalibrationError(message)


def _validate(observed) -> dict[str, tuple[float, float, float]]:
    _check(isinstance(observed, dict), "Observação deve ser um objeto.")
    _check(
        set(observed) == set(PATCH_NAMES),
        f"Observação deve ter exatamente os patches {PATCH_NAMES}.",
    )
    clean = {}
    for name in PATCH_NAMES:
        rgb = observed[name]
        _check(
            isinstance(rgb, (list, tuple)) and len(rgb) == 3,
            f"Patch {name}: esperado [R, G, B].",
        )
        _check(
            all(isinstance(c, (int, float)) and 0 <= c <= 255 for c in rgb),
            f"Patch {name}: canais devem estar em 0-255.",
        )
        clean[name] = tuple(float(c) for c in rgb)
    return clean


def calibrate(observed) -> dict:
    """Normaliza os patches pelas âncoras neutras, ou recusa.

    Devolve ``verdict`` ``calibrated`` (com ``patches`` normalizados e
    os parâmetros estimados) ou ``calibration_unreliable`` (com
    ``problems``; ``patches`` é ``None`` — nunca entregar uma
    normalização em que não se pode confiar).
    """
    clean = _validate(observed)
    black, white = clean["black"], clean["white"]
    problems = []
    ranges = [white[i] - black[i] for i in range(3)]
    if min(ranges) < MIN_DYNAMIC_RANGE:
        problems.append(
            f"faixa dinâmica insuficiente: white-black por canal "
            f"{[round(r, 1) for r in ranges]} < {MIN_DYNAMIC_RANGE:g}"
        )
    if any(c >= 255 - CLIP_EPSILON for c in white):
        problems.append(
            "branco clipado (canal em 255): ganho real desconhecido"
        )
    if all(c <= CLIP_EPSILON for c in black):
        problems.append(
            "preto esmagado (todos os canais em 0): offset real "
            "desconhecido"
        )
    if problems:
        return _result("calibration_unreliable", problems, None, clean)

    gains = [255.0 / r for r in ranges]
    normalized = {
        name: tuple(
            min(255.0, max(0.0, (rgb[i] - black[i]) * gains[i]))
            for i in range(3)
        )
        for name, rgb in clean.items()
    }
    gray_residual = max(abs(normalized["gray128"][i] - 128.0)
                        for i in range(3))
    if gray_residual > MAX_GRAY_RESIDUAL:
        problems.append(
            f"resíduo do gray128 = {gray_residual:.1f} > "
            f"{MAX_GRAY_RESIDUAL:g}: suspeita de não-linearidade "
            "(gamma/tone mapping) fora do modelo afim"
        )
        return _result("calibration_unreliable", problems, None, clean,
                       gains=gains, gray_residual=gray_residual)
    return _result("calibrated", [], normalized, clean,
                   gains=gains, gray_residual=gray_residual)


def _result(verdict, problems, patches, clean, gains=None,
            gray_residual=None) -> dict:
    return {
        "target": TARGET,
        "slot": 4,
        "control_entry_untouched": 674,
        "verdict": verdict,
        "problems": problems,
        "anchors": {name: list(clean[name]) for name in ANCHORS},
        "gains": [round(g, 4) for g in gains] if gains else None,
        "offsets": list(clean["black"]),
        "gray128_residual": (
            round(gray_residual, 2) if gray_residual is not None else None
        ),
        "patches": (
            {name: [round(c, 2) for c in rgb]
             for name, rgb in patches.items()}
            if patches is not None else None
        ),
        "erases_tint_signature": True,
        "evidence": "D",
        "native_ready": False,
        "note": (
            "Normalizar por canal apaga a assinatura de tinta por "
            "canal: direto x tint da branca seguem inseparáveis e "
            "nunca devem ser separados por esta via. A calibração só "
            "recupera a separação cinza/máscara R/permutações sob "
            "exposição, balanço de branco e lift de preto."
        ),
    }


def evaluate(observed) -> dict:
    """Classificação bruta x calibrada da mesma observação."""
    clean = _validate(observed)
    raw = channel_observation.classify(
        {name: list(rgb) for name, rgb in clean.items()})
    calibration = calibrate(clean)
    calibrated = None
    if calibration["verdict"] == "calibrated":
        calibrated = channel_observation.classify(calibration["patches"])
    return {
        "target": TARGET,
        "control_entry_untouched": 674,
        "raw": raw,
        "calibration": calibration,
        "calibrated": calibrated,
        "evidence": "D",
        "native_ready": False,
    }


def synthetic_distortion_sweep() -> dict:
    """Mede RMSE bruto x calibrado sob distorções sintéticas crescentes."""
    predictions = channel_observation.predictions()
    distortions = {
        "leve": ((1.05, 1.0, 0.95), 6.0, 0.9),
        "moderada": ((1.12, 1.0, 0.82), 14.0, 0.78),
        "forte": ((1.25, 1.0, 0.70), 25.0, 0.7),
    }
    rows = {}
    for label, (gains, offset, exposure) in distortions.items():
        rows[label] = {}
        for hypothesis in ("slot4_direct_rgb", "grayscale_luma",
                           "perm_bgr", "red_mask_tinted"):
            observed = {
                name: [min(255.0, max(0.0, exposure * gains[i] * c
                                      + offset))
                       for i, c in enumerate(rgb)]
                for name, rgb in predictions[hypothesis].items()
            }
            result = evaluate(observed)
            rows[label][hypothesis] = {
                "raw_verdict": result["raw"]["verdict"],
                "raw_rmse": result["raw"]["scores"][0]["rmse"],
                "calibrated_verdict": (
                    result["calibrated"]["verdict"]
                    if result["calibrated"] else None
                ),
                "calibrated_hypothesis": (
                    result["calibrated"]["hypothesis"]
                    if result["calibrated"] else None
                ),
                "calibrated_rmse": (
                    result["calibrated"]["scores"][0]["rmse"]
                    if result["calibrated"] else None
                ),
            }
    return {"distortions": rows, "evidence": "D", "native_ready": False}


def to_markdown() -> str:
    sweep = synthetic_distortion_sweep()["distortions"]
    lines = [
        "# Calibração fotométrica dos patches R/G/B",
        "",
        ("Evidência D (ferramenta local, arte sintética). Normaliza os "
         "6 patches do slot 4 pelas âncoras neutras black/gray128/white "
         "antes de `backend/channel_observation.py`, corrigindo "
         "exposição, balanço de branco e lift de preto aproximadamente "
         "afins. `native_ready=false`. Alvo: PPSA38500, 01.002.002, "
         "FW 13.60, entrada 1019, controle 674 intacto."),
        "",
        "## Portões de qualidade (recusa = `calibration_unreliable`)",
        "",
        (f"- Faixa dinâmica white-black < {MIN_DYNAMIC_RANGE:g} em "
         "algum canal."),
        "- Branco clipado (canal em 255): ganho real desconhecido.",
        "- Preto esmagado (todos os canais em 0): offset desconhecido.",
        (f"- Resíduo do gray128 normalizado > {MAX_GRAY_RESIDUAL:g}: "
         "suspeita de gamma/tone mapping fora do modelo afim."),
        "",
        "## Limite honesto",
        "",
        ("Normalizar por canal apaga a assinatura de tinta por canal: "
         "direto × tint da branca seguem inseparáveis e nunca devem "
         "ser separados por esta via. A calibração recupera a "
         "separação cinza/máscara R/permutações sob distorção "
         "fotométrica, que sem ela degrada para RMSE próximo ou além "
         "do limiar de `incompatible`."),
        "",
        "## Varredura sintética (RMSE bruto → calibrado)",
        "",
        "| Distorção | Hipótese | Bruto | Calibrado |",
        "|---|---|---|---|",
    ]
    for label, hypotheses in sweep.items():
        for hypothesis, row in hypotheses.items():
            lines.append(
                f"| {label} | `{hypothesis}` | {row['raw_verdict']} "
                f"(RMSE {row['raw_rmse']}) | "
                f"{row['calibrated_verdict']} "
                f"(RMSE {row['calibrated_rmse']}) |"
            )
    lines += [
        "",
        ("Uso: `evaluate(patches)` devolve classificação bruta, "
         "calibração e classificação calibrada; a sessão conjunta "
         "aceita `calibrate_patches=True` e só usa o caminho calibrado "
         "quando os portões passam."),
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--markdown", action="store_true",
                        help="imprime docs/PHOTOMETRIC_CALIBRATION.md")
    args = parser.parse_args()
    if args.markdown:
        print(to_markdown(), end="")
    else:
        print(json.dumps(synthetic_distortion_sweep(), indent=2,
                         ensure_ascii=False))


if __name__ == "__main__":
    main()
