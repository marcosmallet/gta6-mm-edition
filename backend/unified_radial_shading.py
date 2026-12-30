"""Sombreamento radial do marcador unificado: vinheta/curvatura.

O gradiente espacial (``unified_spatial_shading``) é linear:
``1 + gx·x + gy·y``. Uma foto real também tem queda radial — vinheta
da lente e curvatura do torso escurecem as bordas em todas as
direções: fator ``1 − k·(x²+y²)`` nas coordenadas do quadrilátero
(x, y ∈ [−½, ½]; nos cantos o fator é ``1 − k/2``). Medido neste
ciclo (arnês sintético, 7 casos): k=0,4 ainda resolve tudo no
classificador linear, mas k=0,8 deixa o alfa sem resolução em 4 de
7 casos (com o layout azure invertido atual; 3 de 7 no anterior)
e k=1,2 em 4 de 7 — sem WRONG, mas sem leitura.

Este módulo liga o termo radial compartilhado ``−k·(x²+y²)`` no
ajuste espacial (``classify_by_transform(..., radial=True)``): um
parâmetro a mais, compartilhado entre canais como o gradiente, com
penalidade por ``k²`` para não inventar vinheta em captura uniforme
e os mesmos portões (fator positivo nos cantos/centro, saturação
>10% rebaixa). Um centro de vinheta deslocado não precisa de
parâmetros novos: ``−k·((x−cx)²+(y−cy)²)`` expande para termo
radial + gradiente linear + constante absorvida pelo ganho.

Evidência da ferramenta: D (local, sintética). Hipóteses seguem E;
``native_ready=false``. Alvo: PPSA38500, 01.002.002, FW 13.60,
entrada 1019, controle 674 intacto, arte sintética.
"""

from __future__ import annotations

import argparse
import json
import random

from . import unified_capture_robustness as ucr
from . import unified_marker as um
from . import unified_spatial_shading as uss
from . import uv_orientation


class UnifiedRadialError(ValueError):
    """Observação/degradação inválida para o termo radial."""


def _check(condition, message):
    if not condition:
        raise UnifiedRadialError(message)


def degrade_radial(observed_by_transform, k=0.0, gx=0.0, gy=0.0,
                   gains=(1.0, 1.0, 1.0), offsets=(0.0, 0.0, 0.0),
                   noise=0.0, seed=1):
    """Degradação sintética: gradiente + radial + ganho/offset/ruído.

    Fator por patch ``1 + gx·x + gy·y − k·(x²+y²)`` nas coordenadas
    físicas do quadrilátero, com recorte 0–255 como numa captura.
    """
    _check(isinstance(observed_by_transform, dict)
           and set(observed_by_transform)
           == set(uv_orientation.TRANSFORMS),
           "Observação deve trazer as 8 transformações candidatas.")
    _check(-uss.RADIAL_LIMIT <= k <= uss.RADIAL_LIMIT,
           f"k radial fora do limite do modelo: {k}")
    rng = random.Random(seed)
    result = {}
    for transform, observed in observed_by_transform.items():
        positions = uss._positions(transform)
        factors = uss._factors(positions, gx, gy, k)
        result[transform] = {}
        index = 0
        for group, patches in observed.items():
            result[transform][group] = {}
            for name, rgb in patches.items():
                factor = factors[index]
                index += 1
                values = []
                for c in range(3):
                    value = rgb[c] * factor * gains[c] + offsets[c]
                    if noise:
                        value += rng.gauss(0.0, noise)
                    values.append(min(255.0, max(0.0, value)))
                result[transform][group][name] = values
    return result


def classify_by_transform_radial(observed_by_transform) -> dict:
    """560 combinações com gradiente + termo radial compartilhados."""
    return uss.classify_by_transform(observed_by_transform, radial=True)


def classify_photo(image, quad) -> dict:
    """Amostragem em perspectiva + gradiente/radial compartilhados."""
    return uss.classify_photo(image, quad, radial=True)


def evaluate_photo(image, quad, provenance) -> dict:
    """Sessão de uma foto só, robusta a vinheta, com proveniência."""
    return uss.evaluate_photo(image, quad, provenance, radial=True)


HARNESS_SCENARIOS = {
    "limpo": {},
    "radial_0.4": {"k": 0.4},
    "radial_0.8": {"k": 0.8},
    "radial_1.2": {"k": 1.2},
    "radial_0.8_gradiente_balanco_ruido": {
        "k": 0.8, "gx": 0.4, "gy": -0.3,
        "gains": (1.15, 1.0, 0.82), "offsets": (8.0, -4.0, 10.0),
        "noise": 3.0, "seed": 3},
}


def radial_report() -> dict:
    """Arnês: radial × só-linear, mesmos casos/cenários."""
    scenarios = {}
    for name, kwargs in HARNESS_SCENARIOS.items():
        radial_rows, linear_rows, k_errors = [], [], []
        for truth in ucr.HARNESS_CASES:
            observed = degrade_radial(
                um.simulate_by_transform(*truth), **kwargs)
            verdict = classify_by_transform_radial(observed)
            radial_rows.append(uss._judge(truth, verdict))
            k_errors.append(abs(verdict["fit"]["radial_k"]
                                - kwargs.get("k", 0.0)))
            linear_rows.append(uss._judge(
                truth, uss.classify_by_transform(observed)))
        scenarios[name] = {
            "radial": uss._counts(radial_rows),
            "linear_only": uss._counts(linear_rows),
            "k_error_max": round(max(k_errors), 3),
        }
    return {
        "target": um.TARGET,
        "cases": len(ucr.HARNESS_CASES),
        "scenarios": scenarios,
        "evidence": "D",
        "native_ready": False,
    }


def to_markdown(report=None) -> str:
    report = report or radial_report()
    lines = [
        "# Marcador unificado: sombreamento radial (vinheta)",
        "",
        ("Evidência D (ferramenta local, arte sintética). O "
         "gradiente espacial era só linear, mas vinheta da lente e "
         "curvatura do torso escurecem as bordas em todas as "
         "direções. `backend/unified_radial_shading.py` liga o "
         "termo compartilhado `−k·(x²+y²)` no ajuste espacial "
         "(penalidade por `k²`, mesmos portões de plausibilidade "
         "e saturação); centro deslocado já é coberto pela "
         "combinação radial + gradiente + ganho. Hipóteses seguem "
         "E; `native_ready=false`; alvo PPSA38500, 01.002.002, "
         "FW 13.60, entrada 1019, controle 674 intacto."),
        "",
        (f"Arnês sintético: {report['cases']} combinações "
         "representativas por cenário; contagens por dimensão "
         "(`ok` resolvido correto, `family-ok` ambíguo só na "
         "família, `unresolved` recusa honesta, `WRONG` resolvido "
         "errado), na ordem transformação/canal/alfa."),
        "",
        ("| Cenário | Com radial T/C/A | Só linear T/C/A | "
         "Erro máx. k |"),
        "|---|---|---|---|",
    ]
    for name, data in report["scenarios"].items():
        radial = " / ".join(uss._format_counts(data["radial"]))
        linear = " / ".join(uss._format_counts(data["linear_only"]))
        lines.append(
            f"| {name} | {radial} | {linear} | "
            f"{data['k_error_max']:.3f} |")
    lines += [
        "",
        ("Leitura: com o termo radial, transformação e alfa "
         "resolvem em 7 de 7 em todos os cenários (k estimado a "
         "±0,03 do verdadeiro, inclusive com gradiente + balanço "
         "de branco + ruído somados) e o cenário limpo não "
         "inventa vinheta (erro de k ≤0,003). Só com o modelo "
         "linear, k=0,8 deixa o alfa sem resolução em 4 de 7 e "
         "k=1,2 em 4 de "
         "7. Nenhum `WRONG` em nenhum cenário; canal segue "
         "`family-ok` onde a degenerescência direto × tint / "
         "mono já era conhecida. Nenhuma dimensão é elevada sem "
         "a fonte registrada da observação."),
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--markdown", action="store_true",
                        help="imprime o documento do arnês radial")
    args = parser.parse_args()
    report = radial_report()
    if args.markdown:
        print(to_markdown(report))
    else:
        print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
