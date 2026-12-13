"""Reaplique o pacote na memória e compare contra a imagem final."""

import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path

from PIL import Image


def check(folder: Path):
    with zipfile.ZipFile(folder / "stamp.zip") as z:
        if set(z.namelist()) != {"mask.png", "stamp.png", "manifest.json"}:
            raise ValueError("Conteúdo inesperado")
        if sum(i.file_size for i in z.infolist()) > 32 * 1024**2:
            raise ValueError("Pacote grande demais")
        meta = json.loads(z.read("manifest.json"))

        def read(name):
            raw = z.read(name)
            if hashlib.sha256(raw).hexdigest() != meta["files"][name]:
                raise ValueError("Hash inválido")
            return Image.open(io.BytesIO(raw))

        with (
            Image.open(folder / "original.png") as base,
            Image.open(folder / "modified.png") as final,
        ):
            if hashlib.sha256(base.tobytes()).hexdigest() != meta["basePixels"]:
                raise ValueError("Base divergente")
            base.paste(read("stamp.png"), meta["box"], read("mask.png"))
            if base.size != final.size or base.tobytes() != final.tobytes():
                raise ValueError("Pixels divergentes")
    return True


if __name__ == "__main__":
    if check(Path(sys.argv[1])):
        print("OK · reconstrução idêntica")
