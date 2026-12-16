"""Repeatable CPU bench with original synthetic art. No game assets are opened."""

import argparse
import json
import os
from pathlib import Path
from time import perf_counter, process_time

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageStat

from backend.dds_author import (
    FILTERS,
    PROFILE,
    audit,
    author,
    decode_level,
    mip_blocks,
    mip_images,
)
from backend.mm_pack import BOX, SIZES, digest


def fixture(kind):
    image = Image.new("RGBA", (1024, 1024))
    draw = ImageDraw.Draw(image)
    low = kind == "low"
    for y in range(160, 484):
        for x in range(228, 796):
            u = (x - 228) / 567
            v = (y - 160) / 323
            if low:
                rgb = (115 + round(28 * u), 121 + round(20 * v), 127)
            else:
                rgb = (round(255 * u), round(255 * v), round(255 * (1 - u)))
            draw.point((x, y), (*rgb, round(255 * v)))
    for size, y in ((1, 518), (2, 550), (4, 582), (8, 630)):
        for x in range(228, 796, size * 3):
            draw.rectangle(
                (x, y, min(x + size - 1, 796), y + 24),
                fill=(132, 142, 139, 194) if low else (230, 30, 130, 220),
            )
    for j in range(8):
        for i in range(16):
            if (i + j) % 2 == 0:
                x, y = 241 + 14 * i, 690 + 14 * j
                draw.rectangle(
                    (x, y, x + 13, y + 13), fill=(123, 136, 143, 190) if low else "gold"
                )
    draw.ellipse((510, 690, 738, 824), fill=(132, 145, 148, 184))
    draw.text(
        (237, 855),
        "M&M TEST 001",
        font=ImageFont.load_default(size=65),
        fill=(112, 122, 126, 180) if low else (240, 252, 55, 255),
    )
    assert image.getchannel("A").getbbox()[0] >= BOX[0]
    return image


def composite(image, background):
    return Image.alpha_composite(
        Image.new("RGBA", image.size, (background,) * 3 + (255,)), image
    ).convert("RGB")


def contact_sheet(dds, tag, output):
    blocks = mip_blocks(dds)
    sheet = Image.new("RGB", (9 * 168, 380), (222, 222, 222))
    draw = ImageDraw.Draw(sheet)
    draw.text((10, 8), tag, fill="black")
    for level, size in enumerate(SIZES):
        image = decode_level(blocks, size)
        draw.text((level * 168 + 6, 28), f"Mip {level} · {size}", fill="black")
        for row, bg in enumerate((0, 255)):
            view = composite(image, bg).resize((160, 160), Image.Resampling.NEAREST)
            sheet.paste(view, (level * 168 + 4, 48 + row * 164))
    sheet.save(output)


def run(kind, filter_name, profile, output, refine_tail=False):
    image = fixture(kind)
    wall = perf_counter()
    cpu = process_time()
    levels = list(mip_images(image, filter_name))
    t = perf_counter()
    payload = author(levels, profile, refine_tail=refine_tail)
    encoded = perf_counter()
    quality = audit(payload, levels)
    for n, item in zip(SIZES, quality, strict=True):
        decoded = decode_level(mip_blocks(payload), n)
        item["edge_energy"] = [
            round(
                ImageStat.Stat(
                    composite(decoded, bg).convert("L").filter(ImageFilter.FIND_EDGES)
                ).mean[0],
                3,
            )
            for bg in (0, 255)
        ]
    tag = f"{kind}-{filter_name}-{profile}"
    if output:
        contact_sheet(payload, tag, output / (tag + ".png"))
    return {
        "fixture": kind,
        "filter": filter_name,
        "profile": profile,
        "refine_tail": refine_tail,
        "resample_s": round(t - wall, 4),
        "encode_s": round(encoded - t, 4),
        "total_s": round(perf_counter() - wall, 4),
        "cpu_s": round(process_time() - cpu, 4),
        "sha256": digest(payload),
        "levels": quality,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    parser.add_argument(
        "--profile", choices=("alpha_fast", "alpha_basic"), default=PROFILE
    )
    parser.add_argument("--filters", nargs="+", choices=FILTERS, default=list(FILTERS))
    parser.add_argument("--refine-tail", action="store_true")
    parser.add_argument(
        "--fixtures", nargs="+", choices=("chart", "low"), default=["chart", "low"]
    )
    args = parser.parse_args()
    if args.output:
        args.output.mkdir(exist_ok=False)
    rows = [
        run(kind, filt, args.profile, args.output, args.refine_tail)
        for kind in args.fixtures
        for filt in args.filters
    ]
    raw = json.dumps({"cpu_count": os.cpu_count(), "runs": rows}, indent=2)
    if args.output:
        (args.output / "report.json").write_text(raw, encoding="utf-8")
    print(raw)


if __name__ == "__main__":
    main()
