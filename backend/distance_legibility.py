"""Legibilidade a distância da estampa: modelo paramétrico angular + tela/mip.

Frente independente indicada em ``docs/REMAINING_BLOCKERS.md`` (qualidade:
"faltam referência fotométrica da peça e ensaio de legibilidade a
distância") enquanto a exportação real das 11.171 peças e um provedor
nativo não estão disponíveis.

Duas lentes independentes, ambas com premissas explícitas:

1. Angular (impressão física hipotética): a largura real da estampa na
   peça é desconhecida (F), então varremos larguras assumidas de
   15–30 cm mapeadas aos 1024 px da textura. A altura angular de um
   caractere é comparada a referências convencionais de acuidade:
   5′ (optótipo 20/20, limiar), 10′ (leitura confortável) e 20′
   (leitura de relance). São referências de óptica, não medição do jogo.
2. Tela/mip: se a estampa ocupa ``S`` px na tela, o mip amostrado é
   ≈ ``log2(1024/S)`` e a altura efetiva do caractere é
   ``h * S / 1024`` px de tela; adotamos ≥6 px como limiar e ≥10 px
   como confortável (regra tipográfica assumida, não medida no jogo).
   Conecta com ``backend/mip_legibility.py``: no mip 64×64 o BOX ainda
   preserva traço original de 16 px.

Isto é evidência D (laboratório local, arte sintética): não prova
tamanho real da estampa, filtragem na GPU, shader do jogo nem
integração nativa (``native_ready=false``). O controle 674 não é lido
nem alterado. Alvo: PPSA38500, 01.002.002, FW 13.60, entrada 1019.
"""

from __future__ import annotations

import argparse
import json
import math

TEXTURE_PX = 1024
PRINT_WIDTHS_CM = (15.0, 20.0, 25.0, 30.0)
DISTANCES_M = (1.0, 2.0, 3.0, 5.0, 10.0)
CHAR_HEIGHTS_PX = (16, 24, 32, 48, 64, 96)
SCREEN_WIDTHS_PX = (1024, 512, 256, 128, 64, 32)
# Referências convencionais de acuidade (minutos de arco).
THRESHOLDS_ARCMIN = {"limiar_20_20": 5.0, "confortavel": 10.0, "relance": 20.0}
SCREEN_THRESHOLD_PX = 6.0
SCREEN_COMFORTABLE_PX = 10.0
EVIDENCE = "D"
TARGET = {
    "title": "PPSA38500",
    "version": "01.002.002",
    "firmware": "13.60",
    "entry": 1019,
    "control": 674,
}


class DistanceLegibilityError(ValueError):
    """Parâmetro de legibilidade a distância inválido."""


def _check(condition, message):
    if not condition:
        raise DistanceLegibilityError(message)


def _positive(value, name):
    _check(
        isinstance(value, (int, float)) and not isinstance(value, bool)
        and math.isfinite(value) and value > 0,
        f"{name} deve ser número positivo finito",
    )


def char_height_cm(char_px, print_width_cm, texture_px=TEXTURE_PX):
    """Altura física assumida do caractere, em cm."""
    _positive(char_px, "char_px")
    _positive(print_width_cm, "print_width_cm")
    _positive(texture_px, "texture_px")
    return char_px / texture_px * print_width_cm


def angular_arcmin(char_px, print_width_cm, distance_m, texture_px=TEXTURE_PX):
    """Altura angular do caractere em minutos de arco."""
    _positive(distance_m, "distance_m")
    height_cm = char_height_cm(char_px, print_width_cm, texture_px)
    return math.degrees(2 * math.atan(height_cm / (2 * distance_m * 100))) * 60


def classify_angular(arcmin):
    _check(
        isinstance(arcmin, (int, float)) and math.isfinite(arcmin) and arcmin >= 0,
        "arcmin deve ser número finito não negativo",
    )
    if arcmin >= THRESHOLDS_ARCMIN["relance"]:
        return "relance"
    if arcmin >= THRESHOLDS_ARCMIN["confortavel"]:
        return "confortavel"
    if arcmin >= THRESHOLDS_ARCMIN["limiar_20_20"]:
        return "limiar_20_20"
    return "abaixo_do_limiar"


def min_char_px(print_width_cm, distance_m, threshold_arcmin,
                texture_px=TEXTURE_PX):
    """Menor altura de caractere (px de textura) que atinge o limiar."""
    _positive(print_width_cm, "print_width_cm")
    _positive(distance_m, "distance_m")
    _positive(threshold_arcmin, "threshold_arcmin")
    _positive(texture_px, "texture_px")
    height_cm = 2 * distance_m * 100 * math.tan(
        math.radians(threshold_arcmin / 60) / 2
    )
    return math.ceil(height_cm / print_width_cm * texture_px)


def mip_level(screen_width_px, texture_px=TEXTURE_PX):
    """Nível de mip aproximado quando a estampa ocupa S px de tela."""
    _positive(screen_width_px, "screen_width_px")
    _positive(texture_px, "texture_px")
    if screen_width_px >= texture_px:
        return 0
    return min(8, round(math.log2(texture_px / screen_width_px)))


def effective_screen_px(char_px, screen_width_px, texture_px=TEXTURE_PX):
    _positive(char_px, "char_px")
    _positive(screen_width_px, "screen_width_px")
    _positive(texture_px, "texture_px")
    return char_px * screen_width_px / texture_px


def classify_screen(effective_px):
    _check(
        isinstance(effective_px, (int, float))
        and math.isfinite(effective_px) and effective_px >= 0,
        "effective_px deve ser número finito não negativo",
    )
    if effective_px >= SCREEN_COMFORTABLE_PX:
        return "confortavel"
    if effective_px >= SCREEN_THRESHOLD_PX:
        return "limiar"
    return "abaixo_do_limiar"


def assess(char_px, print_width_cm, distance_m, screen_width_px):
    """Veredito combinado das duas lentes para um cenário."""
    arcmin = angular_arcmin(char_px, print_width_cm, distance_m)
    effective = effective_screen_px(char_px, screen_width_px)
    return {
        "char_px": char_px,
        "print_width_cm_assumed": print_width_cm,
        "distance_m": distance_m,
        "screen_width_px": screen_width_px,
        "angular_arcmin": round(arcmin, 2),
        "angular_class": classify_angular(arcmin),
        "mip_level": mip_level(screen_width_px),
        "effective_screen_px": round(effective, 2),
        "screen_class": classify_screen(effective),
        "evidence": EVIDENCE,
        "native_ready": False,
    }


def analyze():
    """Varredura completa + recomendação de altura mínima de caractere."""
    angular = []
    for width in PRINT_WIDTHS_CM:
        for distance in DISTANCES_M:
            angular.append({
                "print_width_cm_assumed": width,
                "distance_m": distance,
                "min_char_px": {
                    name: min_char_px(width, distance, arcmin)
                    for name, arcmin in THRESHOLDS_ARCMIN.items()
                },
            })
    screen = []
    for screen_px in SCREEN_WIDTHS_PX:
        screen.append({
            "screen_width_px": screen_px,
            "mip_level": mip_level(screen_px),
            "effective_char_px": {
                str(h): round(effective_screen_px(h, screen_px), 2)
                for h in CHAR_HEIGHTS_PX
            },
            "min_char_px_limiar": math.ceil(
                SCREEN_THRESHOLD_PX * TEXTURE_PX / screen_px
            ),
            "min_char_px_confortavel": math.ceil(
                SCREEN_COMFORTABLE_PX * TEXTURE_PX / screen_px
            ),
        })
    # Cenário de referência para a homenagem: estampa assumida de 25 cm.
    reference = {
        "print_width_cm_assumed": 25.0,
        "min_char_px_confortavel_por_distancia": {
            str(d): min_char_px(25.0, d, THRESHOLDS_ARCMIN["confortavel"])
            for d in DISTANCES_M
        },
    }
    return {
        "target": TARGET,
        "evidence": EVIDENCE,
        "native_ready": False,
        "assumptions": {
            "texture_px": TEXTURE_PX,
            "print_widths_cm": list(PRINT_WIDTHS_CM),
            "thresholds_arcmin": THRESHOLDS_ARCMIN,
            "screen_threshold_px": SCREEN_THRESHOLD_PX,
            "screen_comfortable_px": SCREEN_COMFORTABLE_PX,
            "real_print_width": "desconhecida (F); varredura assumida",
        },
        "angular": angular,
        "screen": screen,
        "reference": reference,
    }


def render_markdown(report):
    lines = [
        "# Legibilidade a distância (modelo paramétrico)",
        "",
        "Evidência D (laboratório local, arte sintética). A largura real da",
        "estampa é desconhecida (F): as larguras abaixo são assumidas e",
        "mapeadas aos 1024 px da textura. Limiares angulares são referências",
        "convencionais de acuidade (5′ = optótipo 20/20; 10′ confortável;",
        "20′ relance), não medição do jogo. `native_ready=false`; controle",
        "674 intacto. Alvo: PPSA38500, 01.002.002, FW 13.60, entrada 1019.",
        "",
        "## Altura mínima de caractere (px de textura) por largura × distância",
        "",
        "| Estampa assumida | Distância | Limiar 5′ | Confortável 10′ | Relance 20′ |",
        "|---|---|---|---|---|",
    ]
    for row in report["angular"]:
        m = row["min_char_px"]
        lines.append(
            f"| {row['print_width_cm_assumed']:.0f} cm | {row['distance_m']:.0f} m "
            f"| {m['limiar_20_20']} | {m['confortavel']} | {m['relance']} |"
        )
    lines += [
        "",
        "## Lente de tela/mip (altura mínima de caractere em px de textura)",
        "",
        "| Estampa na tela | Mip ≈ | Limiar (≥6 px tela) | Confortável (≥10 px tela) |",
        "|---|---|---|---|",
    ]
    for row in report["screen"]:
        lines.append(
            f"| {row['screen_width_px']} px | {row['mip_level']} "
            f"| {row['min_char_px_limiar']} | {row['min_char_px_confortavel']} |"
        )
    ref = report["reference"]["min_char_px_confortavel_por_distancia"]
    lines += [
        "",
        "## Leitura para a homenagem",
        "",
        "Com estampa assumida de 25 cm, texto confortável (10′) pede",
        "caractere de pelo menos "
        + ", ".join(f"{v} px a {float(k):.0f} m" for k, v in ref.items())
        + ". Na lente de tela, quando a estampa ocupa 128 px (mip ≈3),",
        "confortável pede ≥80 px de textura; a 64 px de tela (mip ≈4, onde",
        "o BOX ainda preserva traço de 16 px — `docs/MIP_LEGIBILITY.md`),",
        "≥160 px. Ou seja: nomes grandes leem de longe; texto miúdo só de",
        "perto, independentemente do filtro de mip. Confirmar na peça/jogo",
        "segue pendente de referência fotométrica e de integração nativa.",
        "",
    ]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--markdown", metavar="PATH", help="grava o Markdown")
    parser.add_argument("--json", action="store_true", help="imprime JSON")
    args = parser.parse_args(argv)
    report = analyze()
    if args.markdown:
        with open(args.markdown, "w", encoding="utf-8") as handle:
            handle.write(render_markdown(report))
    if args.json or not args.markdown:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
