"""Arte sintética portátil. A aplicação continua exclusiva do ensaio local."""

import hashlib
import io
import json
import zipfile

from PIL import Image

from backend.rage import checked_audit, verified_probe
from backend.settings import atomic, sha

from .probe_color import BOX, HASH, REL, compose


def make_bundle(base, tested):
    # Desenhar de novo em tela vazia evita copiar até pixels RGB invisíveis do jogo.
    clean = Image.new("RGBA", (1024, 1024))
    clean.paste("white", BOX)
    drawing, _ = compose(clean)
    patch = drawing.crop(BOX)
    raw = io.BytesIO()
    patch.save(raw, format="PNG")
    data = raw.getvalue()
    meta = {
        "type": "mm-studio-local-art-v1",
        "title": "M&M TEST 001",
        "gamePath": REL,
        "index": 1019,
        "hash": HASH,
        "canvas": [1024, 1024],
        "box": list(BOX),
        "image": "stamp.png",
        "format": "RGBA8",
        "blend": "replace",
        "sha256": hashlib.sha256(data).hexdigest(),
        "target": "BC7 sRGB",
        "levels": 9,
        "consoleValidated": False,
    }
    bundle = io.BytesIO()
    with zipfile.ZipFile(bundle, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json", json.dumps(meta, indent=2))
        z.writestr("stamp.png", data)
    with zipfile.ZipFile(bundle) as z:
        loaded = json.loads(z.read("manifest.json"))
        encoded = z.read(loaded["image"])
        if hashlib.sha256(encoded).hexdigest() != loaded["sha256"]:
            raise ValueError("Arte divergente.")
        with Image.open(io.BytesIO(encoded)) as img:
            rebuilt = base.copy()
            rebuilt.paste(img, tuple(loaded["box"]))
        if (
            rebuilt.mode != tested.mode
            or rebuilt.size != tested.size
            or rebuilt.tobytes() != tested.tobytes()
        ):
            raise ValueError("A arte não reproduziu todos os canais do PNG de teste.")
    return bundle.getvalue()


def main():
    report, info = verified_probe(True)
    if not report:
        raise ValueError("Falta o teste RGB.")
    folder = report.parent
    audit = json.loads((folder / "audit-dds.json").read_bytes())
    if not checked_audit(info, audit) or sha(folder / "test.png") != info["testSHA256"]:
        raise ValueError("Auditoria ausente ou divergente.")
    with (
        Image.open(folder / "base/1019.png") as original,
        Image.open(folder / "test.png") as test,
    ):
        data = make_bundle(original.convert("RGBA"), test)
    dest = folder / "MM-TEST-001.zip"
    atomic(dest, data)
    print(dest, len(data), sha(dest))


if __name__ == "__main__":
    main()
