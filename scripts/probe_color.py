"""Prova RGB local da camiseta branca, sem comunicação com o console."""

import json
import xml.etree.ElementTree as ET

from PIL import Image, ImageDraw, ImageFont

from backend.settings import atomic

from .copy_assets import LOG
from .probe_outline import probe

REL = "data/ttdb/peds/decorations_3_3.ttpf"
HASH = "9AD9A9CD2697B2E7"
BOX = (168, 16, 856, 1008)
COLORS = ["#ff2671", "#733cf0", "#00ceed", "#ffdf38", "#19d68d"]


def verify_item():
    folder = LOG / "openrage-clear"
    records = ET.parse(folder / "0x2040000.pso.xml").getroot().find("hash_76D87206")
    pieces = {records[i].text: records[i + 1] for i in range(0, len(records), 2)}
    target = str(int(HASH, 16))

    def masks(k):
        return [x.get("value") for x in pieces[k].findall(".//MaskTextures/Item")]

    k = "hash_4215264C"
    ref = "hash_E5EBEF7F"
    if [name for name in pieces if target in masks(name)] != [k] or masks(k) != masks(
        ref
    )[:4] + [target]:
        raise ValueError("Referências de máscara divergentes")
    if (
        pieces[k].find("ColorTint").attrib != pieces[ref].find("ColorTint").attrib
        or pieces[k].findall(".//MaskTints/Item")[4].get("value") != "0"
    ):
        raise ValueError("Coloração inesperada")
    if (folder / "0x1900000.pso.xml").read_bytes().count(target.encode()) != 1:
        raise ValueError("Rever as referências no segundo PSO")


def compose(im):
    if im.getbbox() != BOX:
        raise ValueError("Área da estampa divergente")
    out = im.copy()
    out.paste((0, 0, 0, 0), BOX)
    draw = ImageDraw.Draw(out)
    for y in range(225, 800):
        t = (y - 225) / 575
        draw.line(
            (205, y, 818, y),
            fill=(int(252 - 225 * t), int(28 + 100 * t), int(131 + 113 * t), 255),
        )
    for text, y, sz in [("M&M", 392, 206), ("TEST 001", 576, 114)]:
        font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", sz)
        draw.text((512, y), text, font=font, anchor="mm", fill="white")
    for i, color in enumerate(COLORS):
        x = 244 + 110 * i
        draw.rounded_rectangle((x, 685, x + 95, 764), 14, fill=color)
    return out, BOX


def preview(work):
    with Image.open(work / "check/1019.png") as im:
        canvas = Image.new("RGB", (688, 670), "white")
        crop = im.crop((168, 177, 856, 847))
        canvas.paste(crop, mask=crop.getchannel("A"))
        canvas.save(work / "preview.png")


def main():
    verify_item()
    work, r = probe(REL, 1019, "hash_" + HASH, "Bc7UnormSrgb", compose, "rgb-", preview)
    with (
        Image.open(work / "check/1019.png") as output,
        Image.open(work / "test.png") as src,
    ):
        points = [(290 + 110 * i, 724) for i in range(5)]
        r["samples"] = [
            {"input": src.getpixel(p), "output": output.getpixel(p)} for p in points
        ]
    r["maxSampleError"] = max(
        abs(a - b) for x in r["samples"] for a, b in zip(x["input"], x["output"])
    )
    r["passed"] = bool(
        r["changedAlpha"]
        and r["sourceUnchanged"]
        and r["metadataUnchanged"]
        and all(r["neighborsEqual"].values())
        and not r["outsideRGBAbounds"]
        and r["originalBytes"] == r["copyBytes"]
        and r["maxSampleError"] <= 8
    )
    atomic(work / "validation.json", json.dumps(r, indent=2).encode())
    print(json.dumps(r))
    if not r["passed"]:
        raise ValueError("Inspecione as diferenças")


if __name__ == "__main__":
    main()
