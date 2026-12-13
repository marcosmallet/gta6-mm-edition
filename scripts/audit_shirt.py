"""Compara todas as exportações DDS e as nove resoluções da estampa em disco."""

import hashlib
import json
import struct
from pathlib import Path
from tempfile import TemporaryDirectory

from backend.rage import cli, verified_probe
from backend.settings import atomic, sha, space

from .copy_assets import LOG, ROOT
from .probe_color import REL, verify_item
from .probe_outline import run


def mip_blocks(dds):
    if len(dds) < 148 or dds[:4] != b"DDS " or dds[84:88] != b"DX10":
        raise ValueError("Esperado DDS DX10.")
    height, width, _, depth, count = struct.unpack_from("<5I", dds, 12)
    pixel_size, flags = struct.unpack_from("<2I", dds, 76)
    if (
        struct.unpack_from("<I", dds, 4)[0] != 124
        or pixel_size != 32
        or not flags & 4
        or depth > 1
        or struct.unpack_from("<I", dds, 112)[0] != 0
        or struct.unpack_from("<I", dds, 144)[0] > 4
    ):
        raise ValueError("Cabeçalho DDS incompatível com o leitor local.")
    fmt, dimension, misc, array = struct.unpack_from("<4I", dds, 128)
    if (width, height, count, fmt, dimension, misc, array) != (
        1024,
        1024,
        9,
        99,
        3,
        0,
        1,
    ):
        raise ValueError(
            f"Perfil DDS divergente: {width}x{height} {count} {fmt} {dimension} {misc} {array}"
        )
    offset = 148
    result = {}
    for i in range(count):
        size = width >> i
        length = ((size + 3) // 4) ** 2 * 16
        result[size] = memoryview(dds)[offset : offset + length].toreadonly()
        offset += length
    if offset != len(dds):
        raise ValueError("Tamanho DDS divergente.")
    return result


def levels(dds):
    return {
        str(size): hashlib.sha256(blocks).hexdigest()
        for size, blocks in mip_blocks(dds).items()
    }


def collect(folder, total):
    paths = {p.name: p for p in folder.glob("*.dds")}
    if set(paths) != {f"{i}.dds" for i in range(total)}:
        raise ValueError(
            f"Cobertura incompleta ou entradas compostas: {len(paths)} de {total}."
        )
    entries = {name: sha(path) for name, path in paths.items()}
    return entries, levels(paths["1019.dds"].read_bytes())


def compare(a, b):
    left, base = a
    right, test = b
    if left.keys() != right.keys() or "674.dds" not in left:
        raise ValueError("Catálogos divergentes.")
    changes = sorted(k for k in left if left[k] != right[k])
    if changes != ["1019.dds"]:
        raise ValueError(f"Alterações divergentes: {changes[:10]}")
    if (
        len(base) != 9
        or base.keys() != test.keys()
        or any(base[k] == test[k] for k in base)
    ):
        raise ValueError("Cadeia de resoluções incompleta ou inalterada.")
    return {
        "total": len(left),
        "unchanged": len(left) - 1,
        "changed": changes,
        "navySHA256": left["674.dds"],
        "levelsOriginal": base,
        "levelsTest": test,
    }


def main():
    report, info = verified_probe(True)
    if not report:
        raise ValueError("Ensaio RGB ausente.")
    verify_item()
    folder = report.parent
    exe = cli()
    space(folder, 3 * info["originalBytes"])
    manifest = json.loads((LOG / "manifest.json").read_bytes())
    if info["originalSHA256"] != manifest["verified"][REL]:
        raise ValueError("Manifesto divergente.")
    snapshots = []
    for path, key in [
        (ROOT / REL, "originalSHA256"),
        (folder / "test.ttpf", "copySHA256"),
    ]:
        print("Verificando", path.name, flush=True)
        if path.resolve() != path or sha(path) != info[key]:
            raise ValueError("Arquivo divergente.")
        with TemporaryDirectory(dir=folder, prefix="dds-") as tmp:
            print(
                run(exe, folder, "ttpf", "export", path, tmp, "--format", "dds")[-220:],
                flush=True,
            )
            snapshots.append(collect(Path(tmp), info["total"]))
    result = compare(*snapshots)
    result.update({k: info[k] for k in ("originalSHA256", "copySHA256")})
    atomic(folder / "audit-dds.json", json.dumps(result, indent=2).encode())
    print(result["total"], result["changed"])


if __name__ == "__main__":
    main()
