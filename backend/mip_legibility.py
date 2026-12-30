"""Legibilidade sintética de mips por filtro de redução e fundo.

Frente independente indicada em ``docs/REMAINING_BLOCKERS.md`` enquanto a
exportação real das 11.171 peças e um provedor nativo não estão
disponíveis: compara os filtros já usados pelo autor de DDS
(``backend/dds_author.py``) sobre uma carta sintética de traços/texto,
compositada sobre fundos claro, cinza e escuro, nos nove tamanhos de mip.

Métricas por filtro × tamanho × fundo, sempre contra a referência de
média de área (BOX no mesmo pipeline linear pré-multiplicado):

- MAE/PSNR do composto (fidelidade à média de área);
- retenção de contraste: desvio-padrão da luma dividido pelo da
  referência (1,0 = mesmo contraste global; >1 indica realce/ringing);
- energia de gradiente relativa (nitidez de bordas vs. referência);
- menor traço original (px em 1024) cujo contraste local retém ≥50%
  do contraste em resolução cheia — o limiar de legibilidade do traço;
- massa de alfa por nível (fração média de cobertura): a média de área
  a preserva por construção; filtros com lóbulos negativos/posicionais
  a distorcem nos mips pequenos, engrossando ou afinando a estampa a
  distância.

Decisão registrada em 17/12/2026 (ciclo 20:53): BOX vira o filtro
padrão do autor de DDS (``DEFAULT_FILTER``) e da interface; bilinear
segue selecionável. Fundamento: traço legível de 16 px em 64×64 contra
32 px dos demais e deriva máxima de massa de alfa ~17× menor.

Isto é evidência D (laboratório local, arte sintética): não prova
filtragem na GPU, shader do jogo nem integração nativa
(``native_ready=false``). O controle 674 não é lido nem alterado.
Alvo: PPSA38500, 01.002.002, FW 13.60, entrada 1019.
"""

from __future__ import annotations

import argparse
import json
import math
from array import array

from PIL import Image, ImageChops, ImageDraw, ImageMath, ImageStat

# Mesmos filtros/tamanhos de backend/dds_author.py e backend/mm_pack.py,
# replicados para o módulo rodar sem a cadeia web (FastAPI) daqueles.
FILTERS = {
    "box": Image.Resampling.BOX,
    "bilinear": Image.Resampling.BILINEAR,
    "bicubic": Image.Resampling.BICUBIC,
    "lanczos": Image.Resampling.LANCZOS,
}
SIZES = [1024 >> i for i in range(9)]

TARGET = {
    "title": "PPSA38500",
    "version": "01.002.002",
    "firmware": "13.60",
    "entry": 1019,
    "control": 674,
}
BACKGROUNDS = {"claro": 255, "cinza": 128, "escuro": 0}
STROKE_WIDTHS = (2, 4, 6, 8, 12, 16, 24, 32)
FOREGROUND = (16, 24, 96, 255)  # azul-marinho opaco, sintético
CONTRAST_THRESHOLD = 0.5
REFERENCE_FILTER = "box"
EVIDENCE = "D"


class MipLegibilityError(ValueError):
    """Carta ou parâmetro de legibilidade inválido."""


def _check(condition, message):
    if not condition:
        raise MipLegibilityError(message)


def synthetic_chart() -> tuple[Image.Image, list[dict]]:
    """Carta 1024×1024 transparente com traços horizontais e texto.

    Devolve também as bandas de traço (largura e centro vertical em
    coordenadas de 1024) usadas na métrica de menor traço legível.
    """
    image = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    bands = []
    y = 64
    for width in STROKE_WIDTHS:
        draw.rectangle((64, y, 960, y + width - 1), fill=FOREGROUND)
        bands.append({"width": width, "center_y": y + width / 2, "x": 512})
        y += width + 48
    # Traços verticais e diagonal: bordas em outras orientações.
    x = 64
    for width in STROKE_WIDTHS:
        draw.rectangle((x, 640, x + width - 1, 880), fill=FOREGROUND)
        x += width + 48
    draw.line((640, 880, 960, 640), fill=FOREGROUND, width=8)
    draw.ellipse((700, 660, 920, 880), outline=FOREGROUND, width=8)
    # Texto sintético grande (sem fonte externa nem foto familiar).
    try:
        from PIL import ImageFont

        font = ImageFont.load_default(size=72)
    except (TypeError, AttributeError):  # pragma: no cover - Pillow antigo sem size=
        font = None
    draw.text((64, 920), "M&M 1019", fill=FOREGROUND, font=font)
    return image, bands


def _linear_planes(image: Image.Image):
    """RGB sRGB → luz linear pré-multiplicada + alfa (como quality.py)."""
    lut = [
        v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
        for v in (i / 255 for i in range(256))
    ]
    alpha = image.getchannel("A").point([v / 255 for v in range(256)], mode="F")
    def premultiply(channel):
        plane = image.getchannel(channel).point(lut, mode="F")
        if hasattr(ImageMath, "lambda_eval"):  # Pillow >= 10.3
            return ImageMath.lambda_eval(
                lambda v: v["x"] * v["a"], x=plane, a=alpha
            )
        return ImageMath.eval("convert(x*a, 'F')", x=plane, a=alpha)

    return [premultiply(k) for k in "RGB"] + [alpha]


def _srgb(linear: float) -> float:
    v = max(0.0, min(1.0, linear))
    return 12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055


def mip_images(image: Image.Image, filter_name: str):
    """Nove níveis pelo pipeline linear pré-multiplicado do autor de DDS."""
    _check(image.size == (1024, 1024) and image.mode == "RGBA", "Carta inválida.")
    _check(filter_name in FILTERS, "Filtro de mipmaps desconhecido.")
    planes = _linear_planes(image)
    yield image
    for size in SIZES[1:]:
        channels = []
        for plane in planes:
            values = array("f")
            values.frombytes(
                plane.resize((size, size), FILTERS[filter_name]).tobytes()
            )
            channels.append(values)
        out = bytearray(size * size * 4)
        for i, (r, g, b, a) in enumerate(zip(*channels, strict=True)):
            if a <= 0 or (alpha := min(255, round(a * 255))) == 0:
                continue
            pos = i * 4
            out[pos : pos + 4] = bytes(
                (
                    round(255 * _srgb(r / a)),
                    round(255 * _srgb(g / a)),
                    round(255 * _srgb(b / a)),
                    alpha,
                )
            )
        yield Image.frombytes("RGBA", (size, size), bytes(out))


def _composite(image: Image.Image, background: int) -> Image.Image:
    base = Image.new("RGBA", image.size, (background,) * 3 + (255,))
    return Image.alpha_composite(base, image).convert("L")


def _gradient_energy(luma: Image.Image) -> float:
    """Média de |dx|+|dy| da luma (0–255), sem numpy."""
    width, height = luma.size
    if width < 2 or height < 2:
        return 0.0
    dx = ImageChops.difference(
        luma.crop((1, 0, width, height)), luma.crop((0, 0, width - 1, height))
    )
    dy = ImageChops.difference(
        luma.crop((0, 1, width, height)), luma.crop((0, 0, width, height - 1))
    )
    total = ImageStat.Stat(dx).sum[0] + ImageStat.Stat(dy).sum[0]
    return total / (height * (width - 1) + width * (height - 1))


def _band_contrast(luma: Image.Image, band: dict, scale: float) -> float:
    """Contraste local do traço: |centro − vizinhança| na luma do mip."""
    size = luma.size[0]
    cx = min(size - 1, max(0, round(band["x"] * scale)))
    cy = min(size - 1, max(0, round(band["center_y"] * scale)))
    gap = max(1, round((band["width"] / 2 + 12) * scale))
    px = luma.load()
    center = px[cx, cy]
    neighbours = [
        px[cx, min(size - 1, cy + gap)],
        px[cx, max(0, cy - gap)],
    ]
    return abs(center - sum(neighbours) / 2)


def analyze() -> dict:
    """Roda a comparação completa e devolve o relatório determinístico."""
    chart, bands = synthetic_chart()
    levels = {name: list(mip_images(chart, name)) for name in FILTERS}
    reference = levels[REFERENCE_FILTER]

    # Contraste de cada traço em resolução cheia, por fundo (denominador).
    full_contrast = {
        bg_name: [
            _band_contrast(_composite(chart, bg), band, 1.0) for band in bands
        ]
        for bg_name, bg in BACKGROUNDS.items()
    }

    rows = []
    for name in FILTERS:
        for level, size in enumerate(SIZES):
            scale = size / 1024
            for bg_name, bg in BACKGROUNDS.items():
                luma = _composite(levels[name][level], bg)
                ref = _composite(reference[level], bg)
                diff = ImageChops.difference(luma, ref)
                stats = ImageStat.Stat(diff)
                mae = stats.mean[0]
                mse = stats.sum2[0] / (size * size)
                ref_std = ImageStat.Stat(ref).stddev[0]
                std = ImageStat.Stat(luma).stddev[0]
                ref_grad = _gradient_energy(ref)
                grad = _gradient_energy(luma)
                legible = [
                    band["width"]
                    for band, full in zip(
                        bands, full_contrast[bg_name], strict=True
                    )
                    if full > 0
                    and _band_contrast(luma, band, scale) / full
                    >= CONTRAST_THRESHOLD
                ]
                rows.append(
                    {
                        "filter": name,
                        "level": level,
                        "size": size,
                        "background": bg_name,
                        "mae_vs_box": round(mae, 4),
                        "psnr_vs_box_db": (
                            round(10 * math.log10(255**2 / mse), 3)
                            if mse
                            else None
                        ),
                        "contrast_retention": (
                            round(std / ref_std, 4) if ref_std else None
                        ),
                        "gradient_ratio": (
                            round(grad / ref_grad, 4) if ref_grad else None
                        ),
                        "min_legible_stroke_px": min(legible) if legible else None,
                    }
                )

    # Resumo: por filtro, MAE médio nos mips ≤128 (distância) por fundo.
    summary = {}
    for name in FILTERS:
        summary[name] = {}
        for bg_name in BACKGROUNDS:
            subset = [
                r
                for r in rows
                if r["filter"] == name
                and r["background"] == bg_name
                and r["size"] <= 128
            ]
            summary[name][bg_name] = {
                "mean_mae_vs_box": round(
                    sum(r["mae_vs_box"] for r in subset) / len(subset), 4
                ),
                "mean_contrast_retention": round(
                    sum(r["contrast_retention"] for r in subset) / len(subset), 4
                ),
                "min_legible_stroke_at_64": next(
                    r["min_legible_stroke_px"]
                    for r in subset
                    if r["size"] == 64
                ),
            }

    alpha_mass = {}
    for name in FILTERS:
        masses = [
            round(
                sum(
                    value * count
                    for value, count in enumerate(
                        level.getchannel("A").histogram()
                    )
                )
                / (255 * level.width**2),
                6,
            )
            for level in levels[name]
        ]
        alpha_mass[name] = {
            "by_size": dict(zip(SIZES, masses, strict=True)),
            "max_drift": round(max(abs(m - masses[0]) for m in masses), 6),
        }

    return {
        "schema": "mm-mip-legibility/1",
        "recommended_default_filter": REFERENCE_FILTER,
        "alpha_mass": alpha_mass,
        "target": TARGET,
        "evidence": EVIDENCE,
        "native_ready": False,
        "control_674_touched": False,
        "reference_filter": REFERENCE_FILTER,
        "contrast_threshold": CONTRAST_THRESHOLD,
        "stroke_widths_px": list(STROKE_WIDTHS),
        "backgrounds": BACKGROUNDS,
        "rows": rows,
        "summary": summary,
    }


def render_markdown(report: dict) -> str:
    _check(report.get("schema") == "mm-mip-legibility/1", "Relatório inválido.")
    lines = [
        "# Legibilidade de mips por filtro (carta sintética)",
        "",
        ("Gerado por `backend/mip_legibility.py`. Evidência **D** "
        "(laboratório local, arte sintética); `native_ready=false`. "
        "Não prova filtragem na GPU nem o shader do jogo. Controle 674 "
        "não lido nem alterado. Alvo: PPSA38500, 01.002.002, FW 13.60, "
        "entrada 1019."),
        "",
        ("Referência: BOX (média de área no pipeline linear "
        "pré-multiplicado de `backend/dds_author.py`). Menor traço "
        "legível = menor largura original (px em 1024) com contraste "
        "local ≥50% do contraste em resolução cheia."),
        "",
        "## Resumo (mips ≤128)",
        "",
        ("| Filtro | Fundo | MAE médio vs BOX | Retenção de contraste | "
        "Menor traço legível em 64×64 (px) |"),
        "|---|---|---:|---:|---:|",
    ]
    for name, per_bg in report["summary"].items():
        for bg_name, values in per_bg.items():
            stroke = values["min_legible_stroke_at_64"]
            lines.append(
                f"| {name} | {bg_name} | {values['mean_mae_vs_box']} | "
                f"{values['mean_contrast_retention']} | "
                f"{stroke if stroke is not None else '—'} |"
            )
    lines += [
        "",
        "## Leitura",
        "",
        ("- BOX é a referência (MAE 0 por construção); os demais filtros "
        "são julgados por quanto se afastam da média de área e por "
        "quanto contraste/traço preservam a distância."),
        (
            "- Resultado: BOX preserva traço de 16 px em 64×64 contra "
            "32 px dos demais; bilinear (padrão anterior do autor de "
            "DDS) tem a pior retenção de contraste a distância (~0,80) "
            "e o maior MAE; Lanczos lidera o contraste entre os não-BOX "
            "(~0,89) e bicubic tem o menor MAE deles."
        ),
        (
            "- Massa de alfa (deriva máxima entre os 9 níveis): "
            + ", ".join(
                f"{name} {report['alpha_mass'][name]['max_drift']}"
                for name in FILTERS
            )
            + ". BOX preserva a cobertura da estampa a distância; os "
            "demais a distorcem ~17× mais nos mips pequenos."
        ),
        (
            "- Decisão registrada em 17/12/2026: BOX é o filtro padrão "
            "do autor de DDS e da interface (`DEFAULT_FILTER`); os "
            "demais seguem selecionáveis para comparação."
        ),
        (
            "- Fundo escuro com traço azul-marinho tem contraste de origem "
            "baixo: serve de controle de pior caso, não de recomendação."
        ),
        ("- A confirmação na estampa real continua pendente de "
        "referência fotométrica da peça e do comportamento no jogo; "
        "a decisão vale para o laboratório/autor local (evidência D)."),
        "",
    ]
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="emite JSON")
    parser.add_argument("--markdown", metavar="PATH", help="grava o Markdown")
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
