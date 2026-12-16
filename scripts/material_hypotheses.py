"""Small reproducible comparison of material hypotheses using synthetic inputs."""

import argparse
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageOps

from backend.dds_author import png_bytes
from backend.mm_pack import digest
from backend.quality import difference

from .benchmark_dds import fixture


def hypotheses(source):
    # Palette values are deliberately synthetic. No game field is interpreted here.
    red, green, blue, alpha = source.split()
    rgb = source.convert("RGB")
    mono = ImageOps.colorize(rgb.convert("L"), "#111a29", "#e8ddbb")
    channel = Image.merge("RGB", (blue, red, green))
    tint = ImageChops.multiply(rgb, Image.new("RGB", source.size, (210, 184, 238)))
    layers = Image.alpha_composite(
        Image.new("RGBA", source.size, (20, 45, 160, 255)),
        Image.merge("RGBA", (red, green, blue, green)),
    ).convert("RGB")
    palette = ImageOps.colorize(rgb.convert("L"), "#191633", "#eceffa", mid="#51a288")
    results = {
        "rgb-direto": rgb,
        "mascara-luma": mono,
        "tint-por-canal": channel,
        "tint-multiplicativo": tint,
        "composicao-em-camadas": layers,
        "paleta": palette,
    }
    for result in results.values():
        result.putalpha(alpha)
    return results


def run(output=None):
    source = fixture("chart")
    records = {}
    for name, image in hypotheses(source).items():
        data = png_bytes(image)
        records[name] = {"sha256": digest(data), "metricas": difference(source, image)}
        if output:
            (output / (name + ".png")).write_bytes(data)
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.output:
        args.output.mkdir(exist_ok=False)
    print(json.dumps(run(args.output), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
