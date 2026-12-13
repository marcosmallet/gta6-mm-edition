"""Compara silhuetas de miniaturas sobre fundo uniforme. Uma pista, sem confirmação de identidade."""

import json

from PIL import Image, ImageChops, ImageStat

from backend.settings import atomic

from .copy_assets import LOG


def signature(file):
    with Image.open(file) as im:
        back = 255 if sum(ImageStat.Stat(im).mean) > 420 else 85
        delta = ImageChops.difference(
            im, Image.new("RGB", im.size, (back,) * 3)
        ).convert("L")
        return delta.point(lambda v: 255 if v > 42 else 0).resize(
            (80, 58), Image.Resampling.BOX
        )


def main():
    base = LOG / "candidates"
    ref = signature(base / "decorations_2_3/912.jpg")
    hits = []
    for folder in sorted(base.glob("decorations_*")):
        scores = json.loads((folder / "scores.json").read_bytes())
        for file in folder.glob("*.jpg"):
            if not file.stem.isdecimal():
                continue
            other = signature(file)
            num = sum(ImageStat.Stat(ImageChops.darker(ref, other)).sum)
            den = sum(ImageStat.Stat(ImageChops.lighter(ref, other)).sum)
            hits.append(
                (
                    round(num / den, 4),
                    folder.name,
                    int(file.stem),
                    scores[file.stem]["hash"],
                )
            )
    hits.sort(reverse=True)
    print(len(hits), hits[:10])
    atomic(LOG / "outline.json", json.dumps(hits[:32], indent=2).encode())


if __name__ == "__main__":
    main()
