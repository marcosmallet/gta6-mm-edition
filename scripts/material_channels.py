"""Estatísticas de canais sobre DDS selecionados, sem guardar arquivos do jogo."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops, ImageStat

from backend.material_audit import etpf, verify
from backend.materials import LAYERS, reference
from backend.mm_pack import TEST_001
from backend.rage import run
from backend.settings import sha, source, space, workspace


def channels(image):
    rgba = image.convert("RGBA")
    red, green, blue, alpha = rgba.split()
    visible = alpha.point(lambda value: 255 if value else 0)
    count = visible.histogram()[255]
    different = ImageChops.lighter(
        ImageChops.difference(red, green), ImageChops.difference(green, blue)
    )
    return {
        "visible": count,
        "alpha_bounds": alpha.getbbox(),
        "different_rgb": count - different.histogram(mask=visible)[0],
        "mean_rgba": [round(v, 3) for v in ImageStat.Stat(rgba, visible).mean]
        if count
        else None,
        "ranges_rgba": ImageStat.Stat(rgba, visible).extrema if count else None,
    }


def measure():
    peds = source() / "data/ttdb/peds"
    targets = [(v.file, v.entry, v.texture_hash, 1024) for v in reference()]
    targets.extend(
        ("peds_loose.ttpf", i, h, 256)
        for i, h in zip((5981, 793, 3677, 2334), LAYERS, strict=True)
    )
    root = workspace()
    space(root, 16 * 1024**2)
    result = {}
    with TemporaryDirectory(dir=root) as tmp:
        for name, index, key, size in targets:
            file = peds / name
            if file.resolve() != file:
                raise ValueError("Caminho divergente")
            verify(etpf(file, index)[:3], (key, size, size), "Textura")
            run("ttpf", "export", file, tmp, "--format", "dds", "--index", index)
            path = Path(tmp) / f"{index}.dds"
            if path.resolve() != path or path.stat().st_size > 2 * 1024**2:
                raise ValueError("DDS inválido")
            digest = sha(path)
            if index in (1019, 674):
                verify(
                    digest,
                    TEST_001.original_dds if index == 1019 else TEST_001.navy,
                    "SHA-256",
                )
            with Image.open(path, formats=["DDS"]) as image:
                verify(image.size, (size, size), "Dimensões")
                result[key] = {"index": index, "sha256": digest, **channels(image)}
    return result


if __name__ == "__main__":
    print(json.dumps(measure()))
