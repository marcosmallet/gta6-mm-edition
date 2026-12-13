"""Ensaio isolado de escrita e reabertura. Sem FTP e sem gravações na origem."""

import json
import subprocess
import uuid

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat

from backend.rage import cli, ttp_rows
from backend.settings import atomic, sha, space

from .copy_assets import LOG, ROOT

REL = "data/ttdb/peds/decorations_2_3.ttpf"
ID = 912
EXPECTED = "hash_8F380686FBCCDD56"


def run(exe, work, *args):
    r = subprocess.run(
        [exe, *map(str, args)],
        cwd=exe.parent,
        capture_output=True,
        check=False,
        timeout=420,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    if r.returncode:
        (work / "error.txt").write_bytes(r.stderr[:8192])
        raise RuntimeError(r.stderr[:600])
    return r.stdout.decode("utf8")


def test_ink(original):
    # Uma única tinta e o alfa da arte experimental, sem inferir o pigmento no jogo.
    box = original.getbbox()
    if box != (44, 168, 980, 856):
        raise ValueError("A região mudou.")
    x0, y0, x1, y1 = box
    alpha = Image.new("L", (x1 - x0, y1 - y0))
    draw = ImageDraw.Draw(alpha)
    for text, y, sz in [("M&M", 198, 292), ("TEST 001", 508, 170)]:
        font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", sz)
        draw.text((alpha.width // 2, y), text, font=font, fill=255, anchor="mm")
    rgb = Image.new("RGBA", alpha.size, (0, 128, 0, 0))
    rgb.putalpha(alpha)
    result = original.copy()
    result.paste(rgb, box)
    return result, box


def verify(before, tested, reopened, box):
    if reopened.size != before.size:
        raise ValueError("Dimensões divergentes.")
    outer = ImageChops.difference(before, reopened)
    outer.paste((0, 0, 0, 0), box)
    diff = ImageChops.difference(tested, reopened)
    alpha = diff.getchannel("A")
    delta = ImageChops.difference(before.getchannel("A"), reopened.getchannel("A"))
    return {
        "changedAlpha": delta.getbbox(),
        "outsideRGBAbounds": outer.getbbox(alpha_only=False),
        "outsideAlpha": outer.getchannel("A").getbbox(),
        "meanAbsError": ImageStat.Stat(diff).mean,
        "meanAlphaError": ImageStat.Stat(alpha).mean[0],
        "largestAlphaError": alpha.getextrema()[1],
    }


def preview(work):
    canvas = Image.new("RGB", (1000, 504), "#161824")
    ctx = ImageDraw.Draw(canvas)
    font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 18)
    for n, (folder, label) in enumerate(
        [
            ("base", "Original · entrada 912"),
            ("check", "Teste · extraído da cópia TTPF"),
        ]
    ):
        with Image.open(work / folder / "912.png") as im:
            ink = im.convert("RGBA")
            ink.thumbnail((442, 442))
            x = 20 + n * 490
            ctx.rounded_rectangle((x, 52, x + 470, 488), radius=14, fill="white")
            canvas.paste(ink, (x + 14, 49), ink)
            ctx.text((x + 2, 17), label, font=font, fill="white")
    canvas.save(work / "comparison.png")


def probe(relative, index_id, expected, fmt, compose, prefix, render):
    exe = cli()
    path = ROOT / relative
    manifest = json.loads((LOG / "manifest.json").read_bytes())
    if (
        path.resolve() != path
        or LOG.resolve() != LOG
        or path.stat().st_size != manifest["sizes"][relative]
    ):
        raise ValueError("Caminho ou tamanho divergente.")
    space(LOG, 3 * path.stat().st_size)
    work = LOG / (prefix + uuid.uuid4().hex[:12])
    work.mkdir()
    print("Ensaio local", work, flush=True)
    out = work / "test.ttpf"

    def info(pack):
        return ttp_rows(run(exe, work, "ttpf", "info", pack))

    def export(pack, folder, index=index_id):
        dest = work / folder
        dest.mkdir(exist_ok=True)
        run(
            exe, work, "ttpf", "export", pack, dest, "--format", "png", "--index", index
        )
        with Image.open(dest / f"{index}.png") as im:
            return im.convert("RGBA")

    rows = info(path)
    if (
        rows[index_id][:3] != (expected, "1024x1024", fmt)
        or "9 mip(s)" not in rows[index_id][-1]
    ):
        raise ValueError("Metadados divergentes.")
    original = export(path, "base")
    tested, box = compose(original)
    png = work / "test.png"
    tested.save(png)
    print("Gerando arquivo em pasta exclusiva", flush=True)
    status = run(exe, work, "ttpf", "replace", path, f"#{index_id}", png, "-o", out)
    print(status[:500], flush=True)
    newrows = info(out)
    reopened = export(out, "check")
    report = {
        "entry": index_id,
        "hash": expected,
        "original": rows[index_id],
        "new": newrows[index_id],
        "total": len(rows),
        "metadataUnchanged": rows == newrows,
        "box": box,
        "originalBytes": path.stat().st_size,
        "copyBytes": out.stat().st_size,
        "testSHA256": sha(png),
        "cli": status[:500],
        **verify(original, tested, reopened, box),
    }
    report["neighborsEqual"] = {
        str(i): export(path, "base", i).tobytes() == export(out, "check", i).tobytes()
        for i in (index_id - 1, index_id + 1)
    }
    report["originalSHA256"] = sha(path)
    report["sourceUnchanged"] = (
        report["originalSHA256"] == manifest["verified"][relative]
    )
    report["copySHA256"] = sha(out)
    report["reopenedPNG"] = sha(work / "check" / f"{index_id}.png")
    atomic(work / "validation.json", json.dumps(report, indent=2).encode())
    render(work)
    return work, report


def main():
    _, report = probe(REL, ID, EXPECTED, "Bc7Unorm", test_ink, "probe-", preview)
    print(json.dumps(report), flush=True)


if __name__ == "__main__":
    main()
