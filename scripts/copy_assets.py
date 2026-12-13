"""Leitura FTP seletiva da sessão offline. Nenhum comando de escrita remota."""

import ftplib
import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path

BASE = "/mnt/sandbox/PPSA38500_000/app0/"
PEDS = "data/ttdb/peds/"
FILES = [
    PEDS + "peds_loose.ttpf",
    "textures.rpf",
    "common.rpf",
    "data.rpf",
    *[
        PEDS + f"{prefix}_{n}_3.ttpf"
        for prefix in ("decorations", "ttdb_peds")
        for n in range(4)
    ],
    "textures_concat.rpf",
    "pack/story000/story000.rpf",
]
ROOT = Path("D:/GTA6/PPSA38500")
LOG = Path("D:/GTA6/MM-transfer")


def remote(host):
    f = ftplib.FTP(timeout=45)
    f.connect(host, 2121)
    f.login()
    return f


def inventory(host):
    sizes = {}
    with remote(host) as f:
        for d in (PEDS, "", "pack/story000/"):
            rows = []
            f.retrlines("LIST " + BASE + d, rows.append)
            for row in rows:
                parts = row.split()
                if row.startswith("-") and d + parts[-1] in FILES:
                    sizes[d + parts[-1]] = int(parts[4])
    if set(sizes) != set(FILES) or not all(0 < v < 4 * 1024**3 for v in sizes.values()):
        raise ValueError("Confira a montagem e os tamanhos antes de continuar.")
    return sizes


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def write(data):
    tmp = LOG / "manifest.tmp"
    tmp.write_text(json.dumps(data, indent=2))
    for n in range(8):
        try:
            tmp.replace(LOG / "manifest.json")
            return
        except PermissionError:
            if n == 7:
                raise
            time.sleep(0.05 * (n + 1))


def copy(host, name, count, dest):
    part = dest.with_suffix(dest.suffix + ".part")
    start = time.monotonic()
    for attempt in range(5):
        h = hashlib.sha256()
        try:
            offset = part.stat().st_size if part.exists() else 0
            if offset:
                with part.open("rb") as buf:
                    for block in iter(lambda: buf.read(1024 * 1024), b""):
                        h.update(block)
            print(name, "start", offset, "of", count, flush=True)
            if offset < count:
                with remote(host) as ftp, part.open("ab") as out:

                    def save(block, h=h):
                        if out.tell() + len(block) > count:
                            raise ValueError("Excesso de dados")
                        out.write(block)
                        h.update(block)

                    ftp.retrbinary(
                        "RETR " + BASE + name,
                        save,
                        blocksize=512 * 1024,
                        rest=offset or None,
                    )
                    out.flush()
                    os.fsync(out.fileno())
            if part.stat().st_size != count:
                raise OSError("Transferência parcial")
            if digest(part) != h.hexdigest():
                raise ValueError("SHA-256 divergente")
            part.rename(dest)
            print(name, "OK", round(time.monotonic() - start, 1), "s", flush=True)
            return h.hexdigest()
        except (ftplib.error_perm, ValueError):
            if not offset or not part.exists():
                raise
            part.rename(part.with_name(part.name + f".{time.time_ns()}.incomplete"))
        except (OSError, EOFError, ftplib.error_temp) as exc:
            print(str(exc), flush=True)
            time.sleep(4)
    raise OSError(name)


def main(host):
    sizes = inventory(host)
    for p in (ROOT, LOG):
        if p.resolve() != p:
            raise ValueError("Redirecionamento local")
        p.mkdir(exist_ok=True, parents=True)
    path = LOG / "manifest.json"
    data = (
        json.loads(path.read_bytes())
        if path.exists()
        else {"sizes": sizes, "verified": {}}
    )
    if data["sizes"] != sizes:
        raise ValueError("Inventário mudou")
    if shutil.disk_usage(ROOT).free < sum(sizes.values()) + 1024**3:
        raise OSError("Pouco espaço")
    write(data)
    print(len(FILES), "arquivos", sum(sizes.values()), "bytes", flush=True)
    for name in FILES:
        dest = ROOT / name
        if dest.resolve() != dest or dest.is_symlink():
            raise ValueError("Link inesperado")
        if dest.exists():
            if digest(dest) != data["verified"].get(name):
                raise FileExistsError(dest)
            continue
        dest.parent.mkdir(exist_ok=True, parents=True)
        data["verified"][name] = copy(host, name, sizes[name], dest)
        write(data)
    print("Inventário final estável:", inventory(host) == sizes)


if __name__ == "__main__":
    main(sys.argv[1])
