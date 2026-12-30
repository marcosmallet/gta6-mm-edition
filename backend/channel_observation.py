"""Classificador de observação dos marcadores R/G/B (slot 4).

Fecha a ferramenta de falsificação das hipóteses de canal de
``backend/material_preset.py``: dada a cor observada dos 6 patches de
``backend/mask_flags.py``/``backend/marker_dds.py`` (captura ou prévia
autorizada, registrada por quem observa), classifica qual hipótese de
canal explica a observação — ou recusa concluir.

Hipóteses (todas E, nenhuma elevada por este módulo):

- ``slot4_direct_rgb``: RGB passa direto (MaskTint[4]=0 não tinge).
- ``color_tint_multiply_argb`` / ``_abgr``: RGB multiplicado pelo
  ``ColorTint`` da branca (``FFDCE3E5``) nas duas ordens de bytes
  plausíveis, pois a ordem dos canais da paleta não foi interpretada.
- ``grayscale_luma``: slot tratado como máscara monocromática (luma).
- ``red_mask_tinted``: só o canal R modula a tinta (como os slots
  auxiliares 0/1/3, que só têm R não nulo).
- ``perm_*``: permutações de canais no shader (5 não-identidade).

A observação carrega um fator escalar de sombreamento/exposição
desconhecido: ele é ajustado por mínimos quadrados para cada hipótese
antes de comparar (RMSE em 0–255). Consequência medida, não presumida:
o ``ColorTint`` da branca é quase neutro (220/227/229), então
``slot4_direct_rgb`` e as duas hipóteses de tint diferem por RMSE
≈2,4–2,7 após o ajuste — **inseparáveis** com marcadores e exposição
livre. O classificador devolve ``ambiguous`` para essa família em vez
de fingir precisão; o desvio máximo de cor entre direto e tint é de
35/255 (branco), ou seja, a foto RGB é preservada a ±14% de
escurecimento quase neutro sob qualquer uma das duas. Já cinza,
máscara R e permutações se separam por RMSE ≥79.

Evidência da ferramenta: D (local, sintética). ``native_ready=false``;
classificar uma observação não eleva hipótese sem a fonte registrada
da observação. Alvo: PPSA38500, 01.002.002, FW 13.60, entrada 1019,
controle 674 intacto, arte sintética.
"""

from __future__ import annotations

import argparse
import itertools
import json
import math

from .mask_flags import MARKER_PATCHES, TARGET
from .material_preset import VARIANTS

PATCH_NAMES = tuple(name for name, _ in MARKER_PATCHES)
COLOR_TINT_WHITE = VARIANTS["white"]["color_tint"]  # FFDCE3E5
MAX_RMSE = 20.0  # acima disto, nenhuma hipótese explica a observação
MIN_MARGIN = 6.0  # margem RMSE mínima para classificar
# Faixa dinâmica mínima (máx−mín entre patches/canais): sem contraste
# branco×preto, um fundo uniforme escuro "cabe" em qualquer hipótese
# com sombreamento baixo (RMSE < MAX_RMSE) — recusa honesta em vez de
# ambiguidade espúria. 40 ≈ sombreamento 0,16 sobre branco 255.
MIN_DYNAMIC_RANGE = 40.0
SHADING_RANGE = (0.05, 1.5)


class ChannelObservationError(ValueError):
    """Observação ou hipótese inválida."""


def _check(condition, message):
    if not condition:
        raise ChannelObservationError(message)


def _tint_rgb(byte_order: str) -> tuple[int, int, int]:
    raw = bytes.fromhex(COLOR_TINT_WHITE)
    _check(len(raw) == 4 and raw[0] == 0xFF, "ColorTint inesperado.")
    if byte_order == "argb":
        return (raw[1], raw[2], raw[3])
    if byte_order == "abgr":
        return (raw[3], raw[2], raw[1])
    raise ChannelObservationError(f"Ordem de bytes desconhecida: {byte_order}")


def predictions() -> dict[str, dict[str, tuple[float, float, float]]]:
    """Cor prevista de cada patch sob cada hipótese (sombreamento=1)."""
    tint_argb, tint_abgr = _tint_rgb("argb"), _tint_rgb("abgr")
    result: dict[str, dict[str, tuple[float, float, float]]] = {
        "slot4_direct_rgb": {},
        "color_tint_multiply_argb": {},
        "color_tint_multiply_abgr": {},
        "grayscale_luma": {},
        "red_mask_tinted": {},
    }
    for perm in itertools.permutations(range(3)):
        if perm != (0, 1, 2):
            result["perm_" + "".join("rgb"[i] for i in perm)] = {}
    for name, rgb in MARKER_PATCHES:
        r, g, b = (float(c) for c in rgb)
        result["slot4_direct_rgb"][name] = (r, g, b)
        result["color_tint_multiply_argb"][name] = tuple(
            c * t / 255 for c, t in zip(rgb, tint_argb, strict=True)
        )
        result["color_tint_multiply_abgr"][name] = tuple(
            c * t / 255 for c, t in zip(rgb, tint_abgr, strict=True)
        )
        luma = 0.299 * r + 0.587 * g + 0.114 * b
        result["grayscale_luma"][name] = (luma, luma, luma)
        result["red_mask_tinted"][name] = tuple(r / 255 * t for t in tint_argb)
        for perm in itertools.permutations(range(3)):
            if perm != (0, 1, 2):
                key = "perm_" + "".join("rgb"[i] for i in perm)
                result[key][name] = tuple(float(rgb[i]) for i in perm)
    return result


HYPOTHESES = tuple(predictions())


def _validate_observed(observed) -> dict[str, tuple[float, float, float]]:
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
            f"Patch {name}: canais devem estar em 0–255.",
        )
        clean[name] = tuple(float(c) for c in rgb)
    return clean


def _fit(observed, predicted) -> tuple[float, float]:
    """(sombreamento ajustado, RMSE) por mínimos quadrados."""
    num = sum(
        o * p
        for name in PATCH_NAMES
        for o, p in zip(observed[name], predicted[name], strict=True)
    )
    den = sum(p * p for name in PATCH_NAMES for p in predicted[name])
    shading = num / den if den else 0.0
    shading = min(SHADING_RANGE[1], max(SHADING_RANGE[0], shading))
    sse = sum(
        (o - shading * p) ** 2
        for name in PATCH_NAMES
        for o, p in zip(observed[name], predicted[name], strict=True)
    )
    return shading, math.sqrt(sse / (3 * len(PATCH_NAMES)))


def classify(observed) -> dict:
    """Classifica a observação ou recusa (``ambiguous``/``incompatible``)."""
    clean = _validate_observed(observed)
    scores = []
    for name, predicted in predictions().items():
        shading, rmse = _fit(clean, predicted)
        scores.append(
            {"hypothesis": name, "rmse": round(rmse, 3),
             "shading": round(shading, 4)}
        )
    scores.sort(key=lambda s: (s["rmse"], s["hypothesis"]))
    best, second = scores[0], scores[1]
    margin = round(second["rmse"] - best["rmse"], 3)
    candidates = [
        s["hypothesis"] for s in scores
        if s["rmse"] - best["rmse"] < MIN_MARGIN
    ]
    dynamic_range = (
        max(c for rgb in clean.values() for c in rgb)
        - min(c for rgb in clean.values() for c in rgb))
    if best["rmse"] > MAX_RMSE or dynamic_range < MIN_DYNAMIC_RANGE:
        verdict, hypothesis = "incompatible", None
    elif margin < MIN_MARGIN:
        verdict, hypothesis = "ambiguous", None
    else:
        verdict, hypothesis = "classified", best["hypothesis"]
    return {
        "target": TARGET,
        "slot": 4,
        "control_entry_untouched": 674,
        "verdict": verdict,
        "hypothesis": hypothesis,
        "candidates": candidates if verdict == "ambiguous" else [],
        "margin": margin,
        "dynamic_range": round(dynamic_range, 3),
        "scores": scores,
        "evidence": "E",
        "native_ready": False,
        "note": (
            "Classificar não eleva evidência: a fonte da observação "
            "(captura/prévia autorizada, exposição, variante) precisa "
            "ser registrada à parte. Direto × tint da branca são "
            "inseparáveis com sombreamento livre (ver separability())."
        ),
    }


def separability() -> dict:
    """Margem de cada hipótese contra a segunda melhor, observação perfeita."""
    rows = {}
    for name, predicted in predictions().items():
        result = classify({k: list(v) for k, v in predicted.items()})
        rows[name] = {
            "verdict": result["verdict"],
            "margin": result["margin"],
            "nearest_rival": result["scores"][1]["hypothesis"],
            "rival_rmse": result["scores"][1]["rmse"],
            "candidates": result["candidates"],
        }
    direct = predictions()["slot4_direct_rgb"]
    tint = predictions()["color_tint_multiply_argb"]
    max_deviation = max(
        abs(direct[p][i] - tint[p][i])
        for p in PATCH_NAMES for i in range(3)
    )
    return {
        "hypotheses": rows,
        "direct_vs_tint_max_channel_deviation": round(max_deviation, 2),
        "direct_vs_tint_inseparable": (
            rows["slot4_direct_rgb"]["verdict"] == "ambiguous"
        ),
        "evidence": "D",
        "native_ready": False,
    }


def to_markdown() -> str:
    sep = separability()
    lines = [
        "# Observação de canais — classificador dos marcadores R/G/B",
        "",
        ("Alvo: PPSA38500 · 01.002.002 · FW 13.60 · entrada 1019 · "
         "controle 674 · arte sintética. Gerado por "
         "`backend/channel_observation.py`; ferramenta D, hipóteses E, "
         "nenhum nível elevado."),
        "",
        ("Dada a cor observada dos 6 patches do slot 4, o classificador "
         "ajusta um fator escalar de sombreamento/exposição por hipótese "
         "e compara RMSE (0–255). Recusa concluir se a melhor hipótese "
         f"tem RMSE > {MAX_RMSE:g} (`incompatible`), faixa dinâmica "
         f"< {MIN_DYNAMIC_RANGE:g} entre patches (fundo uniforme de "
         "quadrilátero errado caberia em qualquer hipótese com "
         "sombreamento baixo) ou margem "
         f"< {MIN_MARGIN:g} para a segunda (`ambiguous`)."),
        "",
        "## Separabilidade (observação perfeita, sombreamento livre)",
        "",
        "| Hipótese | Veredito | Rival mais próximo | RMSE do rival |",
        "|---|---|---|---|",
    ]
    for name, row in sep["hypotheses"].items():
        lines.append(
            f"| `{name}` | {row['verdict']} | `{row['nearest_rival']}` "
            f"| {row['rival_rmse']} |"
        )
    lines += [
        "",
        (f"- `ColorTint` da branca (`{COLOR_TINT_WHITE}`) é quase neutro: "
         "`slot4_direct_rgb` e as hipóteses de tint diferem por RMSE "
         "≈2,4–2,7 após ajustar o sombreamento — **inseparáveis** com "
         "estes marcadores e exposição livre. O classificador devolve "
         "`ambiguous` para essa família."),
        (f"- Desvio máximo direto × tint: "
         f"{sep['direct_vs_tint_max_channel_deviation']}/255 por canal "
         "(branco). Sob qualquer uma das duas, a foto RGB é preservada "
         "a ±14% de escurecimento quase neutro."),
        ("- Cinza/máscara R/permutações se separam por RMSE ≥79: uma "
         "observação limpa falsifica ou confirma essas famílias."),
        ("- Separar direto × tint exige referência de exposição "
         "conhecida ou declaração de material; não editar o controle "
         "674 para isso. `native_ready=false`."),
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--markdown", action="store_true")
    parser.add_argument(
        "--observed-json",
        help='JSON {"red":[R,G,B],"green":[...],...} com os 6 patches.',
    )
    args = parser.parse_args()
    if args.markdown:
        print(to_markdown())
    elif args.observed_json:
        print(json.dumps(
            classify(json.loads(args.observed_json)), indent=2))
    else:
        print(json.dumps(separability(), indent=2))


if __name__ == "__main__":
    main()
