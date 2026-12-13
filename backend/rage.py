"""Adaptador restrito aos verbos verificados na CLI 0.2.0."""

import hashlib
import json
import re
import sqlite3
import subprocess
import tempfile
import uuid
from contextlib import closing
from pathlib import Path
from threading import Lock

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from PIL import Image, ImageChops
from pydantic import BaseModel, Field

from .settings import DIGEST, config, local, require, sha, source, space, workspace

router = APIRouter(prefix="/api/rage")
lock = Lock()


def cli():
    p = local(config().cli)
    require(
        p.is_file() and sha(p) == DIGEST,
        "CLI ausente ou SHA-256 diferente da versão 0.2.0.",
    )
    return p


def run(*args):
    exe = cli()
    with (
        tempfile.TemporaryFile(dir=workspace()) as out,
        tempfile.TemporaryFile(dir=workspace()) as err,
    ):
        try:
            result = subprocess.run(
                [exe, *map(str, args)],
                check=False,
                stdout=out,
                stderr=err,
                cwd=exe.parent,
                timeout=120,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
        except subprocess.TimeoutExpired:
            raise HTTPException(408, "OpenRage excedeu 120 segundos.")
        err.seek(0)
        require(
            not result.returncode,
            err.read(700).decode(errors="replace") or "OpenRage recusou o arquivo.",
        )
        require(out.tell() < 32 * 1024**2, "Listagem maior que 32 MiB.")
        out.seek(0)
        return out.read().decode("utf8")


class Request(BaseModel):
    origin: str
    inner: str = ""
    action: str = "list"
    index: int = Field(default=0, ge=0)
    q: str = ""
    page: int = Field(default=1, ge=1)
    export: str = ""


def parse(data):
    rows = json.loads(data)
    require(
        isinstance(rows, list)
        and all(
            isinstance(r, dict)
            and {"index", "kind", "hash", "name", "stored", "real", "cipher"}
            <= r.keys()
            for r in rows
        ),
        "JSON inesperado.",
    )
    return rows


def listing(db, p, r):
    if r.action == "wardrobe":
        require(
            not r.inner, "A consulta de kits aceita somente o pacote de nível superior."
        )
        args = ["rpf9", "catalogue", "peds", p]
        if config().exe:
            args += ["--exe", local(config().exe)]
        names = cli().parent / "gta6_names"
        if names.is_dir():
            args += ["--names", names]
        lines = run(*args).splitlines()
        found = [line for line in lines[1:] if r.q.casefold() in line.casefold()]
        return {
            "message": f"Correspondências: {len(found)}. Até 100 exibidas.\n"
            + "\n".join(lines[:1] + found[:100])[:32000]
        }
    stat = p.stat()
    key = json.dumps([str(p), r.inner])
    stamp = f"{stat.st_size}/{stat.st_mtime_ns}"
    db.executescript("""CREATE TABLE IF NOT EXISTS mounts(k PRIMARY KEY,stamp);
    CREATE TABLE IF NOT EXISTS entries(k,i INTEGER,data,PRIMARY KEY(k,i));""")
    if not db.execute(
        "SELECT 1 FROM mounts WHERE k=? AND stamp=?", (key, stamp)
    ).fetchone():
        args = ["rpf9", "list", p]
        if r.inner:
            args.append(r.inner)
        if config().exe:
            args += ["--exe", local(config().exe)]
        names = cli().parent / "gta6_names"
        if names.is_dir():
            args += ["--names", names]
        rows = parse(run(*args, "--json"))
        with db:
            db.execute("DELETE FROM entries WHERE k=?", (key,))
            db.executemany(
                "INSERT INTO entries VALUES(?,?,?)",
                ((key, x["index"], json.dumps(x, ensure_ascii=False)) for x in rows),
            )
            db.execute("INSERT OR REPLACE INTO mounts VALUES(?,?)", (key, stamp))
    if r.action == "extract":
        row = db.execute(
            "SELECT data FROM entries WHERE k=? AND i=?", (key, r.index)
        ).fetchone()
        require(row, "Entrada inexistente.")
        x = json.loads(row[0])
        require(
            not x["cipher"] and max(x["real"] or 0, x["stored"]) <= 64 * 1024**2,
            "Entrada protegida ou superior a 64 MiB.",
        )
        dest = workspace() / uuid.uuid4().hex
        dest.mkdir()
        args = ["rpf9", "extract", p, dest]
        if r.inner:
            args.append(r.inner)
        if config().exe:
            args += ["--exe", local(config().exe)]
        run(*args, "--entry", r.index)
        files = list(dest.rglob("*"))
        require(any(f.is_file() for f in files), "Nenhum recurso extraído.")
        return {
            "message": str(dest),
            "files": [str(f.relative_to(workspace())) for f in files if f.is_file()],
        }
    where = " FROM entries WHERE k=? AND instr(lower(data),?)"
    params = (key, r.q.lower())
    return {
        "total": db.execute("SELECT count(*)" + where, params).fetchone()[0],
        "items": [
            json.loads(a[0])
            for a in db.execute(
                "SELECT data" + where + " ORDER BY i LIMIT 50 OFFSET ?",
                (*params, 50 * (r.page - 1)),
            )
        ],
    }


def ttp_rows(text):
    """Interpreta somente a listagem da CLI verificada, mantendo o hash original."""
    head = re.search(r": (\d+) texture\(s\) for PlayStation 5\b", text)
    require(head, "Cabeçalho PS5 ausente. Confira a versão do pacote.")
    pattern = re.compile(r"^\s*(\d+)\s+(.+?)\s+(\d+x\d+)\s+(\S+)\s+(.+)$")
    rows = {}
    for line in text.splitlines():
        m = pattern.match(line)
        if m:
            i, name, size, fmt, flags = m.groups()
            rows[int(i)] = (name, size, fmt, flags.strip())
    require(
        len(rows) == int(head[1]),
        "A listagem de texturas está incompleta ou tem formato desconhecido.",
    )
    return rows


def inspect_pack(db, p, r):
    stat = p.stat()
    key = json.dumps([str(p), ""])
    stamp = f"ttpf-v1:{stat.st_size}/{stat.st_mtime_ns}"
    db.executescript("""CREATE TABLE IF NOT EXISTS mounts(k PRIMARY KEY,stamp);
    CREATE TABLE IF NOT EXISTS entries(k,i INTEGER,data,PRIMARY KEY(k,i));""")
    if not db.execute(
        "SELECT 1 FROM mounts WHERE k=? AND stamp=?", (key, stamp)
    ).fetchone():
        raw = ttp_rows(run("ttpf", "info", p))
        names = cli().parent / "gta6_names" / "vocabulary.txt"
        named = (
            ttp_rows(run("ttpf", "info", p, "--names", names))
            if names.is_file()
            else raw
        )
        require(
            raw.keys() == named.keys(), "Índices divergentes após consulta de nomes."
        )

        def records():
            for i, (ident, size, fmt, flags) in raw.items():
                require(named[i][1:] == (size, fmt, flags), "Metadados divergentes.")
                name = named[i][0]
                rec = {
                    "index": i,
                    "name": name if name != ident else "",
                    "hash": ident,
                    "kind": fmt,
                    "resolution": size,
                    "read": flags,
                    "ttpf": True,
                }
                yield key, i, json.dumps(rec, ensure_ascii=False)

        with db:
            db.execute("DELETE FROM entries WHERE k=?", (key,))
            db.executemany("INSERT INTO entries VALUES(?,?,?)", records())
            db.execute("INSERT OR REPLACE INTO mounts VALUES(?,?)", (key, stamp))
    where = " FROM entries WHERE k=? AND instr(lower(data),?)"
    params = (key, r.q.lower())
    return {
        "total": db.execute("SELECT count(*)" + where, params).fetchone()[0],
        "items": [
            json.loads(a[0])
            for a in db.execute(
                "SELECT data" + where + " ORDER BY i LIMIT 50 OFFSET ?",
                (*params, 50 * (r.page - 1)),
            )
        ],
    }


def texture(p, r):
    require(
        p.stat().st_size <= 3 * 1024**3, "Limite local de leitura de 3 GiB por pacote."
    )
    if r.action == "info":
        with closing(
            sqlite3.connect(workspace() / "archives.sqlite", timeout=20)
        ) as db:
            return inspect_pack(db, p, r)
    if r.action == "replace":
        require(
            p.stat().st_size <= 256 * 1024**2,
            "Acima de 256 MiB, somente inspeção e exportação seletiva. Escrita não homologada.",
        )
    dest = workspace() / uuid.uuid4().hex
    dest.mkdir()

    def decode(path, folder):
        run("ttpf", "export", path, folder, "--format", "png", "--index", r.index)
        file = folder / f"{r.index}.png"
        require(file.is_file(), "Apenas textura plana 2D.")
        with Image.open(file) as im:
            require(im.width * im.height <= 4194304, "Máximo de 4 MP.")
            return im.convert("RGBA")

    original = decode(p, dest)
    (dest / "source.json").write_text(
        json.dumps({"origin": r.origin, "index": r.index, "root": str(source())})
    )
    if r.action == "png":
        return {"url": f"/api/rage/image/{dest.name}/{r.index}", "message": str(dest)}
    require(
        r.action == "replace" and re.fullmatch("[a-f0-9]{32}", r.export),
        "Exportação inválida.",
    )
    folder = workspace() / r.export
    require(folder.resolve().parent == workspace(), "Destino inválido.")
    modified = folder / "modified.png"
    report = json.loads((folder / "report.json").read_bytes())
    require(
        sha(modified) == report["sha256"]
        and list(original.size) == report["size"]
        and hashlib.sha256(original.tobytes()).hexdigest() == report["basePixels"],
        "A base ou o PNG diverge da entrada.",
    )
    out = dest / "new.ttpf"
    run("ttpf", "replace", p, f"#{r.index}", modified, "-o", out)
    (dest / "check").mkdir()
    check = decode(out, dest / "check")
    require(
        check.size == original.size
        and ImageChops.difference(check, original).getbbox(alpha_only=False),
        "Dimensões divergentes ou nenhuma mudança após reabertura.",
    )
    result = {
        "original": sha(p),
        "new": sha(out),
        "pixels": sha(modified),
        "baseInfo": run("ttpf", "info", p)[:32000],
        "deltaFromPNG": ImageChops.difference(
            check, Image.open(modified).convert("RGBA")
        ).getbbox(alpha_only=False),
        "index": r.index,
        "info": run("ttpf", "info", out)[:32000],
    }
    (dest / "verification.json").write_text(json.dumps(result))
    return {
        "message": str(out)
        + " • SHA-256 "
        + result["new"]
        + " • Reaberto. Compatibilidade não comprovada."
    }


@router.get("/image/{folder}/{index}")
def png(folder: str, index: int):
    require(re.fullmatch("[a-f0-9]{32}", folder), "ID inválido.")
    p = (workspace() / folder / f"{index}.png").resolve()
    require(p.is_relative_to(workspace()) and p.is_file(), "PNG indisponível.")
    return FileResponse(p)


def verified_probe(color: bool = False):
    from scripts.copy_assets import LOG, ROOT

    require(source() == ROOT.resolve(), "Origem diferente.")
    pattern, filename, expected, entry = (
        ("rgb-*/validation.json", "preview.png", "hash_9AD9A9CD2697B2E7", 1019)
        if color
        else ("probe-*/validation.json", "comparison.png", "hash_8F380686FBCCDD56", 912)
    )
    for report in sorted(
        LOG.glob(pattern), key=lambda path: path.stat().st_mtime_ns, reverse=True
    ):
        if report.resolve() != report or not (report.parent / filename).is_file():
            continue
        info = json.loads(report.read_bytes())
        if (
            info.get("hash") == expected
            and info.get("entry") == entry
            and (not color or info.get("passed") is True)
            and info.get("sourceUnchanged")
            and info.get("metadataUnchanged")
            and info.get("outsideRGBAbounds") is None
        ):
            return report, info
    return None, None


def local_restore(report, info):
    path = report.parent / "restore-check.json"
    if path.resolve() != path or not path.is_file():
        return None
    try:
        result = json.loads(path.read_bytes())
        if (
            result["scope"] == "local-temporary-file"
            and result["originalSHA256"]
            == result["restoredSHA256"]
            == info["originalSHA256"]
            and result["copySHA256"] == info["copySHA256"] != info["originalSHA256"]
            and result["bytes"] == info["copyBytes"] == info["originalBytes"]
            and result["blockSize"] == 65536
            and type(result["changedBlocks"]) is int
            and result["changedBlocks"] > 0
        ):
            return {
                "blocks": result["changedBlocks"],
                "checkedUTC": result["checkedUTC"],
            }
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None


def checked_audit(info, audit):
    try:
        sizes = {str(1024 >> i) for i in range(9)}
        return (
            info["passed"] is True
            and info["hash"] == "hash_9AD9A9CD2697B2E7"
            and info["entry"] == 1019
            and info["total"] == audit["total"] == 1716
            and audit["unchanged"] == 1715
            and audit["changed"] == ["1019.dds"]
            and all(info[k] == audit[k] for k in ("originalSHA256", "copySHA256"))
            and info["originalSHA256"] != info["copySHA256"]
            and sizes == audit["levelsOriginal"].keys() == audit["levelsTest"].keys()
            and all(audit["levelsTest"][k] != audit["levelsOriginal"][k] for k in sizes)
        )
    except (KeyError, AttributeError, TypeError):
        return False


def audited_dds(report, info):
    path = report.parent / "audit-dds.json"
    try:
        if path.resolve() == path and path.stat().st_size < 16384:
            audit = json.loads(path.read_bytes())
            if checked_audit(info, audit):
                return {
                    "total": audit["total"],
                    "unchanged": audit["unchanged"],
                    "levels": len(audit["levelsTest"]),
                }
    except (OSError, ValueError):
        pass
    return None


@router.get("/probe")
def probe(color: bool = False):
    report, info = verified_probe(color)
    if not info:
        return {}
    return {
        "hash": info["hash"],
        "entry": info["entry"],
        "size": info["new"][1],
        "format": info["new"][2],
        "maxSampleError": info.get("maxSampleError"),
        "localRestore": local_restore(report, info) if color else None,
        "audit": audited_dds(report, info) if color else None,
        "report": str(report),
    }


@router.get("/probe/comparison")
def probe_comparison(color: bool = False):
    report, _ = verified_probe(color)
    require(report is not None, "Comparação indisponível.")
    img = report.parent / ("preview.png" if color else "comparison.png")
    require(img.resolve() == img, "Caminho inválido.")
    return FileResponse(img)


@router.get("/candidates")
def candidates(q: str = "", group: int = -1, page: int = 1):
    import csv

    from scripts.copy_assets import LOG, ROOT

    if source() != ROOT.resolve():
        return {"total": 0, "items": []}
    items = []
    for n in range(4):
        if group not in (-1, n):
            continue
        folder = LOG / "candidates" / f"decorations_{n}_3"
        if not (folder / "scores.json").is_file():
            continue
        labels = {}
        if (folder / "labels.csv").is_file():
            with (folder / "labels.csv").open(encoding="utf-8-sig", newline="") as f:
                labels = {x["Index"]: x["Text"] for x in csv.DictReader(f)}
        for i, rec in json.loads((folder / "scores.json").read_bytes()).items():
            if not i.isdigit() or not rec.get("score"):
                continue
            label = labels.get(i, "")
            reviewed = rec["hash"] == "hash_8F380686FBCCDD56"
            note = (
                "VICE CITY · contorno em duas linhas (hipótese visual)"
                if reviewed
                else ""
            )
            clean = re.sub("[^A-Z0-9]", "", label.upper()).replace("1", "I")
            if (
                q
                and q.lower()
                not in (
                    label
                    + " "
                    + rec["hash"]
                    + " "
                    + i
                    + " "
                    + clean
                    + " "
                    + note
                    + (" VICECITY" if reviewed else "")
                ).lower()
            ):
                continue
            bonus = (
                40
                if "VICECITY" in clean
                else 16
                if "VICE" in clean or "CITY" in clean
                else 0
            )
            items.append(
                {
                    "pack": n,
                    "index": int(i),
                    "hash": rec["hash"],
                    "label": note or label,
                    "reviewed": reviewed,
                    "score": round(rec["score"] + bonus, 1),
                }
            )
    items.sort(key=lambda x: (not x["reviewed"], -x["score"]))
    start = max(0, page - 1) * 24
    return {"total": len(items), "items": items[start : start + 24]}


@router.get("/candidates/{group}/{index}")
def candidate_thumb(group: int, index: int):
    from scripts.copy_assets import LOG, ROOT

    require(
        source() == ROOT.resolve() and 0 <= group <= 3 and index >= 0,
        "Seleção indisponível.",
    )
    path = (LOG / "candidates" / f"decorations_{group}_3" / f"{index}.jpg").resolve()
    require(path.is_relative_to(LOG) and path.is_file(), "Miniatura indisponível.")
    return FileResponse(path)


@router.get("/search")
def indexed(q: str = ""):
    root = source()
    path = workspace() / "archives.sqlite"
    if not path.exists():
        return []
    hits = []
    with closing(sqlite3.connect(path)) as db:
        if not db.execute(
            "SELECT 1 FROM sqlite_master WHERE name='entries'"
        ).fetchone():
            return []
        for key, data in db.execute(
            "SELECT k,data FROM entries WHERE instr(lower(data),?)", (q.lower(),)
        ):
            archive, inner = json.loads(key)
            p = Path(archive)
            if p.is_relative_to(root):
                hits.append(
                    {
                        "origin": str(p.relative_to(root)),
                        "inner": inner,
                        "item": json.loads(data),
                    }
                )
                if len(hits) >= 100:
                    break
    return hits


@router.post("")
def inspect(r: Request):
    with lock:
        space(workspace(), 512 * 1024**2)
        require(
            re.fullmatch(r"[a-zA-Z0-9_./-]*", r.inner)
            and not r.inner.startswith(("-", "/"))
            and ".." not in r.inner,
            "Seletor inválido.",
        )
        require(":" not in r.origin and not Path(r.origin).anchor, "Caminho inválido.")
        root = workspace() if re.match(r"^[0-9a-f]{32}[/\\]", r.origin) else source()
        p = (root / r.origin).resolve()
        require(p.is_relative_to(root) and p.is_file(), "Recurso indisponível.")
        if r.action in ("info", "png", "replace"):
            require(
                p.suffix.lower() == ".ttpf" or root == workspace(), "Esperado TTPF."
            )
            return texture(p, r)
        require(p.suffix.lower() in (".rpf", ".rpf9"), "Selecione um RPF.")
        with closing(sqlite3.connect(workspace() / "archives.sqlite")) as db:
            return listing(db, p, r)
