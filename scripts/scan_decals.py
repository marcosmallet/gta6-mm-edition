"""Estima a semelhança com uma estampa em duas linhas. Não atribui nomes."""

import json
import sqlite3
import subprocess
import tempfile
import time
from contextlib import closing
from pathlib import Path

from PIL import Image, ImageDraw, ImageStat

from backend.rage import cli
from backend.settings import atomic, source, space, workspace

from .copy_assets import LOG, ROOT

OUTPUT = LOG / "candidates"


def measure(im):
    alpha = im.getchannel("A")
    box = alpha.point(lambda x: 255 if x > 70 else 0).getbbox()
    if not box:
        return None
    x, y, r, b = box
    w, h = r - x, b - y
    if min(w, h) < 48:
        return None
    crop = im.crop(box)
    a = crop.getchannel("A").resize((140, 100), Image.Resampling.BOX)
    mask = a.point(lambda x: 255 if x > 95 else 0)
    area = ImageStat.Stat(mask).mean[0] / 255
    if area < 0.018 or area > 0.93:
        return None
    ys = list(mask.resize((1, 100), Image.Resampling.BOX).get_flattened_data())
    xs = list(mask.resize((140, 1), Image.Resampling.BOX).get_flattened_data())
    mid = min(range(35, 66), key=lambda i: sum(ys[i - 1 : i + 2]))
    top = sum(ys[:mid]) / mid
    bottom = sum(ys[mid:]) / (100 - mid)
    gap = 1 - min(1, sum(ys[mid - 1 : mid + 2]) / 3 / (min(top, bottom) + 1))
    balance = min(top, bottom) / (max(top, bottom) + 1)
    ink = ImageStat.Stat(crop.convert("RGB").resize(mask.size), mask)
    mono = max(0, 1 - sum(ink.stddev) / 240)
    score = (
        30 * gap
        + 22 * balance
        + 10 * mono
        + 10 * (1 - min(1, abs(w / h - 1.45) / 1.2))
        + 14 * (1 - abs(area - 0.33))
        + 14 * sum(v > 4 for v in xs) / 140
    )
    return round(score, 1), crop


def shortlist(path):
    with closing(sqlite3.connect(workspace() / "archives.sqlite")) as db:
        key = json.dumps([str(path), ""])
        return [
            json.loads(data)
            for (data,) in db.execute(
                "SELECT data FROM entries WHERE k=? AND (data LIKE '%Srgb%' OR data LIKE '%Bc7Unorm%') ORDER BY i",
                (key,),
            )
            if min(map(int, json.loads(data)["resolution"].split("x"))) >= 512
        ]


def analyze(path):
    rows = shortlist(path)
    if not rows:
        return False
    exe = cli()
    space(OUTPUT, 512 * 1024**2)
    folder = OUTPUT / path.stem
    folder.mkdir(exist_ok=True)
    results = folder / "scores.json"
    state = json.loads(results.read_bytes()) if results.exists() else {}
    with tempfile.TemporaryDirectory(dir=OUTPUT) as tmp:
        for n, item in enumerate(rows):
            i = str(item["index"])
            if i in state:
                continue
            target = Path(tmp) / (i + ".png")
            result = subprocess.run(
                [exe, "ttpf", "export", path, tmp, "--format", "png", "--index", i],
                cwd=exe.parent,
                check=False,
                capture_output=True,
                timeout=90,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
            if result.returncode or not target.exists():
                state[i] = {"error": "Falha de leitura"}
                continue
            with Image.open(target) as src:
                test = measure(src.convert("RGBA"))
            target.unlink()
            state[i] = {"hash": item["hash"], "score": 0, "format": item["kind"]}
            if test:
                score, crop = test
                crop.thumbnail((216, 194))
                stamp = Image.new("RGB", crop.size, "white")
                stamp.paste(crop, mask=crop.getchannel("A"))
                if sum(ImageStat.Stat(stamp).mean) > 697:
                    stamp = Image.new("RGB", crop.size, "#555555")
                    stamp.paste(crop, mask=crop.getchannel("A"))
                stamp.save(folder / (i + ".jpg"), quality=91)
                state[i]["score"] = score
            if n % 32 == 0:
                atomic(results, json.dumps(state).encode())
                time.sleep(0.2)
    atomic(results, json.dumps(state).encode())
    hits = sorted(
        (int(i) for i, v in state.items() if v.get("score", 0)),
        key=lambda i: -state[str(i)]["score"],
    )
    for k in range(0, len(hits), 48):
        sheet = Image.new("RGB", (8 * 156, 6 * 159), "#e4e4eb")
        for j, i in enumerate(hits[k : k + 48]):
            with Image.open(folder / f"{i}.jpg") as image:
                image.thumbnail((153, 138))
                x, y = j % 8 * 156, j // 8 * 159
                sheet.paste(image, (x + (156 - image.width) // 2, y))
                ImageDraw.Draw(sheet).text((x + 3, y + 139), str(i), fill="black")
        sheet.save(folder / f"page-{k // 48:02d}.jpg", quality=91)
    print(path.name, len(rows), len(hits), flush=True)
    return True


def main():
    if source() != ROOT.resolve():
        raise ValueError("Confirme a origem")
    OUTPUT.mkdir(exist_ok=True)
    todo = [source() / f"data/ttdb/peds/decorations_{n}_3.ttpf" for n in range(4)]
    while todo:
        for path in todo.copy():
            if path.exists() and analyze(path):
                todo.remove(path)
        if todo:
            time.sleep(20)


if __name__ == "__main__":
    main()
