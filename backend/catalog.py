"""Read-only source inventory. Never infer RAGE IDs from filesystem names."""

import hashlib
import io
import os
import sqlite3
import struct
import threading
import time
import uuid
import zipfile
from contextlib import closing
from functools import wraps
from pathlib import Path

from fastapi import APIRouter, HTTPException, Response, UploadFile
from PIL import Image, ImageChops, ImageOps, ImageStat

from .settings import source, space, workspace

MIB = 1 << 20
MAX_BYTES = 32 * MIB
IMAGES = {".jpeg", ".jpg", ".png", ".dds"}
IMAGE_ERRORS = (
    Image.DecompressionBombError,
    OSError,
    ValueError,
    NotImplementedError,
    SyntaxError,
    struct.error,
    OverflowError,
    IndexError,
    KeyError,
)
KEYWORDS = [
    "jason",
    "wardrobe",
    "clothing",
    "apparel",
    "garment",
    "shirt",
    "tshirt",
    "tee",
    "vice",
    "outline",
    "white",
    "metapeds",
]


def decode(data):
    if not 0 < len(data) <= MAX_BYTES:
        raise ValueError("Imagem vazia ou maior que 32 MiB")
    with Image.open(io.BytesIO(data), formats=["JPEG", "PNG", "DDS"]) as original:
        if original.width * original.height > 16_777_216:
            raise ValueError("Imagem maior que 16 MP")
        fmt = original.format
        image = ImageOps.exif_transpose(original).convert("RGBA")
        image.info.clear()
        return image, fmt


def signature(image):
    sample = image.resize((64, 64), Image.Resampling.LANCZOS)
    bg = Image.new("RGB", sample.size, "white")
    bg.paste(sample, mask=sample.getchannel("A"))
    gray = bg.convert("L")
    light = ImageOps.autocontrast(gray).resize((16, 16)).tobytes()
    color = bg.resize((4, 4)).tobytes()
    contrast = int(ImageStat.Stat(gray).stddev[0])
    # Horizontal bands with alternating light/dark strokes are a weak text cue.
    delta = ImageChops.difference(gray, ImageChops.offset(gray, 1, 0))
    bands = delta.point(lambda v: 255 if v > 42 else 0).resize(
        (1, 16), Image.Resampling.BOX
    )
    return light + color + bands.tobytes() + bytes([contrast])


def relevance(name, sig, reference):
    name = name.lower()
    score = sum(3 for keyword in KEYWORDS if keyword in name)
    if "vicecity" in "".join(c for c in name if c.isalnum()):
        score += 12
    if sig and reference:
        difference = sum(abs(a - b) for a, b in zip(sig, reference))
        score += 100 * (1 - difference / (len(sig) * 255))
        score -= abs(sig[-1] - reference[-1]) / 10
    return round(score, 2)


def encode(image):
    buff = io.BytesIO()
    image.save(buff, "PNG")
    return buff.getvalue()


router = APIRouter(prefix="/api/catalog")
lock = threading.Lock()
cancel = threading.Event()
state = {
    "running": False,
    "scanned": 0,
    "changed": 0,
    "errors": 0,
    "cancelled": False,
    "message": "Aguardando indexação",
}


def bounded_env(name, default, maximum):
    try:
        return min(maximum, max(1, int(os.getenv(name, str(default)))))
    except ValueError:
        return default


cache_limit = bounded_env("MM_CACHE_MIB", 64, 512) * MIB
workers = threading.BoundedSemaphore(bounded_env("MM_IMAGE_JOBS", 2, 4))


def limit_images(fn):
    @wraps(fn)
    def scheduled(*args, **kwargs):
        with workers:
            return fn(*args, **kwargs)

    return scheduled


def db_open(base):
    path = base / "catalog.sqlite3"
    if (
        path.is_symlink()
        or path.resolve().parent != base.resolve()
        or (path.exists() and path.stat().st_nlink != 1)
    ):
        raise HTTPException(400, "Banco fora da área permitida")
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    db.executescript("""
    CREATE TABLE IF NOT EXISTS assets(
        id INTEGER PRIMARY KEY AUTOINCREMENT, root TEXT, name TEXT, origin TEXT, size INTEGER,
        mtime INTEGER, hash TEXT, kind TEXT, platform TEXT DEFAULT 'PS5',
        width INTEGER, height INTEGER, format TEXT, mipmaps INTEGER, sig BLOB, error TEXT,
        favorite INTEGER DEFAULT 0, confirmed INTEGER DEFAULT 0, gen TEXT,
        UNIQUE(root,origin)
    );
    CREATE TABLE IF NOT EXISTS reference(root TEXT PRIMARY KEY,sig BLOB);
    CREATE TABLE IF NOT EXISTS thumbs(hash TEXT PRIMARY KEY, png BLOB);
    """)
    return db


def classify(ext):
    if ext in IMAGES:
        return "imagem"
    if ext in {".rpf", ".rpf9"}:
        return "arquivo"
    if ext in {".ptd", ".ytd", ".xtd", ".ttpf"}:
        return "textura"
    if ext in {".pdd", ".pdr", ".ydd", ".ydr", ".obj", ".glb"}:
        return "modelo"
    if ext in {".xml", ".json", ".meta", ".ymt", ".pmt", ".csv", ".txt"}:
        return "metadados"
    return "outro"


def read_small(path):
    with path.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError("Limite de 32 MiB excedido")
        return data


def inventory(db, root, path, gen):
    origin = path.relative_to(root).as_posix()
    stat = path.stat()
    size, stamp = stat.st_size, stat.st_mtime_ns
    prev = db.execute(
        "SELECT id,size,mtime FROM assets WHERE root=? AND origin=?",
        (str(root), origin),
    ).fetchone()
    if prev and prev["size"] == size and prev["mtime"] == stamp:
        db.execute("UPDATE assets SET gen=? WHERE id=?", (gen, prev["id"]))
        return
    ext = path.suffix.lower()
    kind = classify(ext)
    digest = sig = width = height = fmt = mips = error = None
    if size <= MAX_BYTES:
        data = read_small(path)
        digest = hashlib.sha256(data).hexdigest()
        if ext in IMAGES:
            try:
                image, fmt = decode(data)
                width, height = image.size
                sig = signature(image)
                if fmt == "DDS":
                    mips = int.from_bytes(data[28:32], "little") or 1
            except IMAGE_ERRORS:
                error = "Imagem inválida, não suportada ou maior que 16 MP"
    elif ext in IMAGES:
        error = "Arquivo maior que 32 MiB"
    if error:
        state["errors"] += 1
    db.execute(
        """INSERT INTO assets(root,name,origin,size,mtime,hash,kind,width,height,format,mipmaps,sig,error,gen)
    VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)
    ON CONFLICT(root,origin) DO UPDATE SET size=excluded.size,mtime=excluded.mtime,
    hash=excluded.hash,kind=excluded.kind,width=excluded.width,height=excluded.height,
    format=excluded.format,mipmaps=excluded.mipmaps,sig=excluded.sig,error=excluded.error,
    gen=excluded.gen,confirmed=0""",
        (
            str(root),
            path.name,
            origin,
            size,
            stamp,
            digest,
            kind,
            width,
            height,
            fmt,
            mips,
            sig,
            error,
            gen,
        ),
    )
    state["changed"] += 1


def linked(path):
    return (
        bool(path.lstat().st_file_attributes & 1024)
        if os.name == "nt"
        else path.is_symlink()
    )


def run_scan(base, root):
    gen = uuid.uuid4().hex
    failed = False

    def onerror(exc):
        nonlocal failed
        failed = True
        state["errors"] += 1

    try:
        with closing(db_open(base)) as db:
            last_commit = time.monotonic()
            for directory, dirs, files in os.walk(root, onerror=onerror):
                folder = Path(directory)
                dirs[:] = [
                    d
                    for d in dirs
                    if not linked(folder / d)
                    and (folder / d).resolve() != base.resolve()
                    and d != ".git"
                ]
                for name in files:
                    if cancel.is_set():
                        db.commit()
                        state.update(
                            cancelled=True,
                            message="Cancelada. Execute novamente para retomar.",
                        )
                        return
                    if name.endswith((".part", ".incomplete")):
                        continue
                    path = folder / name
                    try:
                        if (
                            linked(path)
                            or not path.is_file()
                            or not path.resolve().is_relative_to(root)
                        ):
                            continue
                        inventory(db, root, path, gen)
                        state["scanned"] += 1
                        if (
                            state["scanned"] % 32 == 0
                            or time.monotonic() - last_commit > 1
                        ):
                            space(base)
                            db.commit()
                            last_commit = time.monotonic()
                    except (OSError, ValueError) as exc:
                        onerror(exc)
            if not failed and root.is_dir():
                db.execute(
                    "DELETE FROM assets WHERE root=? AND gen<>?", (str(root), gen)
                )
            db.commit()
            state["message"] = (
                "Leitura parcial. Verifique a origem."
                if failed
                else "Indexação concluída"
            )
    except (OSError, sqlite3.Error, HTTPException):
        state["errors"] += 1
        state["message"] = (
            "Falha de leitura ou gravação. Verifique a unidade e o espaço."
        )
    finally:
        state["running"] = False


@router.post("/scan")
def scan():
    base, root = workspace(), source().resolve()
    if not root.is_dir() or base.resolve() == root:
        raise HTTPException(400, "Origem inválida")
    space(base)
    with lock:
        if state["running"]:
            raise HTTPException(409, "Indexação em andamento")
        cancel.clear()
        state.update(
            running=True,
            scanned=0,
            changed=0,
            errors=0,
            cancelled=False,
            message="Lendo arquivos",
        )
        threading.Thread(target=run_scan, args=(base, root), daemon=True).start()
    return state.copy()


@router.post("/cancel")
def stop():
    cancel.set()
    return state.copy()


@router.get("/status")
def status():
    result = dict(state, total=0, images=0, confirmed=None, reference=False)
    try:
        root = str(source().resolve())
        base = workspace()
    except HTTPException:
        result["message"] = "Configure a origem e a área de trabalho ou reconecte o HD."
        return result
    with closing(db_open(base)) as db:
        result.update(
            db.execute(
                """SELECT count(*) total,count(sig) images,max(case when confirmed then id end) confirmed
        FROM assets WHERE root=?""",
                (root,),
            ).fetchone()
        )
        result["reference"] = bool(
            db.execute("SELECT 1 FROM reference WHERE root=?", (root,)).fetchone()
        )
    return result


@router.get("/search")
def search(
    q: str = "",
    kind: str = "",
    resolution: str = "",
    hash: str = "",
    origin: str = "",
    platform: str = "",
    favorite: bool = False,
    rank: bool = False,
    page: int = 1,
):
    root = str(source().resolve())
    with closing(db_open(workspace())) as db:
        ref = db.execute("SELECT sig FROM reference WHERE root=?", (root,)).fetchone()
        db.create_function(
            "score",
            2,
            lambda name, sig: (
                relevance(name, sig, ref[0] if ref else None) if rank else 0
            ),
        )
        clause = """ FROM assets WHERE root=? AND instr(lower(origin || ' ' || coalesce(hash,'')),lower(?))
          AND (?='' OR kind=?) AND (?='' OR width || 'x' || height=?)
          AND instr(coalesce(hash,''),lower(?)) AND instr(lower(origin),lower(?))
          AND instr(lower(platform),lower(?)) AND favorite>=? """
        params = (
            root,
            q,
            kind,
            kind,
            resolution,
            resolution.replace("×", "x"),
            hash,
            origin,
            platform,
            favorite,
        )
        total = db.execute("SELECT count(*)" + clause, params).fetchone()[0]
        rows = db.execute(
            """SELECT id,name,origin,kind,hash,size,width,height,format,mipmaps,platform,
            favorite,score(origin,sig) score,(sig IS NOT NULL) preview,error"""
            + clause
            + " ORDER BY score DESC,name COLLATE NOCASE,id LIMIT 24 OFFSET ?",
            (*params, 24 * min(10000000, max(page - 1, 0))),
        )
        return {"total": total, "items": [dict(row) for row in rows]}


def get_asset(db, root, id):
    row = db.execute(
        "SELECT * FROM assets WHERE root=? AND id=?", (str(root), id)
    ).fetchone()
    if not row:
        raise HTTPException(404, "Recurso não encontrado")
    return row


def load_image(root, row):
    if not row["sig"]:
        raise HTTPException(415, "Sem imagem decodificável")
    try:
        path = root / row["origin"]
        if (
            not path.resolve(strict=True).is_relative_to(root)
            or linked(path)
            or not path.is_file()
        ):
            raise HTTPException(403, "Origem fora da pasta selecionada")
        data = read_small(path)
        if hashlib.sha256(data).hexdigest() != row["hash"]:
            raise HTTPException(409, "Arquivo alterado. Atualize o índice.")
        return decode(data)[0]
    except (ValueError, OSError):
        raise HTTPException(
            409, "Arquivo indisponível. Confira a origem e atualize o índice."
        )


@router.get("/image/{id}")
@limit_images
def get_image(id: int, channel: str = ""):
    root = source().resolve()
    with closing(db_open(workspace())) as db:
        img = load_image(root, get_asset(db, root, id))
        if channel:
            if channel.upper() not in img.getbands():
                raise HTTPException(400, "Canal inválido")
            img = img.getchannel(channel.upper())
        return Response(
            encode(img), media_type="image/png", headers={"Cache-Control": "no-store"}
        )


@router.get("/thumb/{id}")
@limit_images
def thumb(id: int):
    root = source().resolve()
    with closing(db_open(workspace())) as db:
        row = get_asset(db, root, id)
        cached = db.execute(
            "SELECT png FROM thumbs WHERE hash=?", (row["hash"],)
        ).fetchone()
        if cached:
            data = cached[0]
        else:
            img = load_image(root, row)
            img.thumbnail((256, 256))
            data = encode(img)
            with db:
                db.execute(
                    "INSERT OR IGNORE INTO thumbs VALUES (?,?)", (row["hash"], data)
                )
                while (
                    db.execute(
                        "SELECT coalesce(sum(length(png)),0) FROM thumbs"
                    ).fetchone()[0]
                    > cache_limit
                ):
                    db.execute(
                        "DELETE FROM thumbs WHERE rowid IN (SELECT rowid FROM thumbs ORDER BY rowid LIMIT 32)"
                    )
        return Response(
            data, media_type="image/png", headers={"Cache-Control": "no-store"}
        )


@router.delete("/cache")
def clear_cache():
    with closing(db_open(workspace())) as db, db:
        db.execute("DELETE FROM thumbs")
    return {"ok": True}


@router.post("/favorite/{id}")
def favorite(id: int):
    root = source().resolve()
    with closing(db_open(workspace())) as db, db:
        get_asset(db, root, id)
        db.execute("UPDATE assets SET favorite=1-favorite WHERE id=?", (id,))
        return {"favorite": bool(get_asset(db, root, id)["favorite"])}


@router.post("/confirm/{id}")
@limit_images
def confirm(id: int):
    root = source().resolve()
    with closing(db_open(workspace())) as db, db:
        row = get_asset(db, root, id)
        load_image(root, row)
        db.execute("UPDATE assets SET confirmed=0 WHERE root=?", (str(root),))
        if not row["confirmed"]:
            db.execute("UPDATE assets SET confirmed=1 WHERE id=?", (id,))
            return {"confirmed": id}
        return {"confirmed": None}


@router.post("/reference")
@limit_images
def set_reference(file: UploadFile):
    root = source().resolve()
    try:
        sig = signature(decode(file.file.read(MAX_BYTES + 1))[0])
    except IMAGE_ERRORS:
        raise HTTPException(
            400, "Referência inválida. Use PNG, JPEG ou DDS de até 32 MiB e 16 MP."
        )
    with closing(db_open(workspace())) as db, db:
        db.execute("INSERT OR REPLACE INTO reference VALUES (?,?)", (str(root), sig))
    return {"reference": True}


@router.delete("/reference")
def remove_reference():
    root = source().resolve()
    with closing(db_open(workspace())) as db, db:
        db.execute("DELETE FROM reference WHERE root=?", (str(root),))
    return {"reference": False}


@router.post("/export")
@limit_images
def export(ids: list[int]):
    if not 1 <= len(ids) <= 24:
        raise HTTPException(400, "Selecione de 1 a 24 imagens")
    root = source().resolve()
    output = io.BytesIO()
    with closing(db_open(workspace())) as db, zipfile.ZipFile(output, "w") as archive:
        for id in dict.fromkeys(ids):
            png = encode(load_image(root, get_asset(db, root, id)))
            if output.tell() + len(png) > 128 * MIB:
                raise HTTPException(413, "Lote maior que 128 MiB. Reduza a seleção.")
            archive.writestr(f"imagem-{id}.png", png)
    return Response(
        output.getvalue(),
        media_type="application/zip",
        headers={
            "Content-Disposition": "attachment; filename=selecao.zip",
            "Cache-Control": "no-store",
        },
    )
