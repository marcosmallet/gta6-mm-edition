import base64
import ftplib
import hashlib
import io
import json
import re
import shutil
import uuid
import zipfile
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageChops

from . import catalog, materials, production, quality, rage, runtime, shadowmount
from .settings import (
    CONFIG,
    Config,
    atomic,
    config,
    require,
    save,
    sha,
    space,
    workspace,
)

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"]
)
app.include_router(rage.router)
app.include_router(runtime.router)
app.include_router(catalog.router)
app.include_router(quality.router)
app.include_router(materials.router)
app.include_router(production.router)
ROOT = Path(__file__).resolve().parents[1]


@app.middleware("http")
async def guard(request: Request, call_next):
    h = request.headers
    if (
        h.get("origin", str(request.base_url).rstrip("/"))
        != str(request.base_url).rstrip("/")
        or h.get("sec-fetch-site") == "cross-site"
    ):
        return JSONResponse({"detail": "Origem inválida"}, 403)
    if request.method in ("POST", "PUT") and (
        not h.get("content-length", "").isdigit()
        or int(h["content-length"]) > 64 * 1024**2
        or h.get("transfer-encoding")
    ):
        return JSONResponse({"detail": "Limite de 64 MiB."}, 413)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'"
    )
    return response


@app.exception_handler(OSError)
@app.exception_handler(ValueError)
async def io_error(req, err):
    return JSONResponse(
        {
            "detail": "Verifique o arquivo, o formato, o espaço e as permissões da pasta."
        },
        400,
    )


@app.get("/api/health")
def health():
    return {"studio": True}


@app.get("/api/config")
def getconfig():
    return config()


@app.put("/api/config")
def configure(c: Config):
    require(
        not catalog.status()["running"]
        if CONFIG.exists() and Path(config().workspace).is_dir()
        else True,
        "Cancele a indexação antes de reconfigurar.",
    )
    save(c)
    return c


@app.get("/api/transfer")
def transfer_status():
    from scripts.copy_assets import FILES, LOG, ROOT

    if not config().source or Path(config().source) != ROOT:
        return {}
    try:
        meta = json.loads((LOG / "manifest.json").read_bytes())
        sizes = meta["sizes"]
        if set(sizes) != set(FILES):
            return {}
        done = 0
        count = 0
        partial = ""
        for name in FILES:
            file = ROOT / name
            if (
                name in meta["verified"]
                and file.exists()
                and file.stat().st_size == sizes[name]
            ):
                done += sizes[name]
                count += 1
            elif Path(str(file) + ".part").exists():
                done += min(Path(str(file) + ".part").stat().st_size, sizes[name])
                partial = file.name
        analysis = LOG / "analysis.json"
        reports = json.loads(analysis.read_bytes()) if analysis.exists() else {}
        return {
            "done": done,
            "total": sum(sizes.values()),
            "count": count,
            "files": len(FILES),
            "partial": partial,
            "textures": sum(
                v.get("total", 0) for k, v in reports.items() if k.endswith(".ttpf")
            ),
            "names": sum(
                v.get("named", 0) for k, v in reports.items() if k.endswith(".ttpf")
            ),
        }
    except (OSError, ValueError, KeyError):
        return {}


@app.get("/api/diagnostics")
def diagnostics():
    try:
        v = rage.run("--version").strip()
    except (OSError, HTTPException):
        v = "Indisponível"
    w = workspace()
    return {
        "cli": v,
        "console": shadowmount.local_observation(),
        "free": shutil.disk_usage(w).free,
        "project": (w / "current.json").exists(),
        "reports": sorted(
            [p.parent.name for p in w.glob("*/report.json")],
            key=lambda x: (w / x / "report.json").stat().st_mtime,
            reverse=True,
        ),
        "backups": sorted([p.stem for p in w.glob("backup-*.json")], reverse=True),
    }


@app.get("/api/project")
def project():
    p = workspace() / "current.json"
    return json.loads(p.read_bytes()) if p.is_file() else None


@app.put("/api/project")
def store(data: dict):
    payload = json.dumps(data).encode()
    require(len(payload) <= 40 * 1024**2, "Projeto superior a 40 MiB.")
    space(workspace(), len(payload) * 2)
    if project():
        backup()
    atomic(workspace() / "current.json", payload)
    return {"ok": True}


@app.post("/api/backup")
def backup():
    from time import time_ns

    p = workspace() / "current.json"
    require(p.is_file(), "Salve o projeto no editor primeiro.")
    space(workspace(), p.stat().st_size)
    name = f"backup-{time_ns()}-{sha(p)}"
    atomic(workspace() / (name + ".json"), p.read_bytes())
    return name


@app.post("/api/restore/{name}")
def restore(name: str):
    require(name in diagnostics()["backups"], "Backup desconhecido.")
    p = workspace() / (name + ".json")
    require(sha(p) == name.split("-")[-1], "Backup corrompido.")
    return store(json.loads(p.read_bytes()))


def decode(value):
    require(
        isinstance(value, str) and value.startswith("data:image/png;base64,"),
        "Esperado PNG.",
    )
    with Image.open(
        io.BytesIO(base64.b64decode(value.split(",", 1)[1], validate=True)),
        formats=["PNG"],
    ) as im:
        require(im.width * im.height <= 4194304, "Máximo de 4 MP.")
        return Image.frombytes("RGBA", im.size, im.convert("RGBA").tobytes())


@app.post("/api/export")
def export(data: dict):
    a, b = map(decode, [data.get("original"), data.get("modified")])
    require(a.size == b.size, "Dimensões incompatíveis.")
    box = ImageChops.difference(a, b).getbbox(alpha_only=False)
    require(box, "Nenhuma alteração.")
    area = data.get("area") or {}
    require(
        isinstance(area, dict) and all(type(area.get(i)) is int for i in "xywh"),
        "Área inválida.",
    )
    x, y, w, h = [area[i] for i in "xywh"]
    require(
        0 <= x <= box[0] < box[2] <= x + w <= a.width
        and 0 <= y <= box[1] < box[3] <= y + h <= a.height,
        "Mudança fora da área.",
    )
    space(workspace(), a.width * a.height * 24)
    d = workspace() / uuid.uuid4().hex
    d.mkdir()
    p = d / "modified.png"
    b.save(p)
    a.save(d / "original.png")
    with Image.open(p) as check:
        require(
            check.tobytes() == b.tobytes() and check.size == a.size,
            "Falha de validação.",
        )
    report = {
        "id": d.name,
        "size": a.size,
        "box": box,
        "format": "PNG RGBA",
        "sha256": sha(p),
        "basePixels": hashlib.sha256(a.tobytes()).hexdigest(),
        "basePNG": sha(d / "original.png"),
        "alphaChanged": a.getchannel("A").tobytes() != b.getchannel("A").tobytes(),
        "ps5": "Sem teste automático",
    }
    match = re.fullmatch(
        r"/api/rage/image/([a-f0-9]{32})/[0-9]+", str(data.get("base", ""))
    )
    if match:
        link = workspace() / match[1] / "source.json"
        if link.is_file() and link.resolve().is_relative_to(workspace()):
            ref = json.loads(link.read_bytes())
            if ref.pop("root") == str(rage.source()):
                report["ttpf"] = ref
    delta = ImageChops.difference(a, b).crop(box)
    channels = delta.split()
    mask = ImageChops.lighter(
        ImageChops.lighter(*channels[:2]), ImageChops.lighter(*channels[2:])
    ).point(lambda v: 255 if v else 0)
    Image.composite(b.crop(box), Image.new("RGBA", mask.size), mask).save(
        d / "stamp.png"
    )
    mask.save(d / "mask.png")
    manifest = {
        "format": "MM-local-1",
        "size": a.size,
        "box": box,
        "basePixels": report["basePixels"],
        "files": {k: sha(d / k) for k in ("stamp.png", "mask.png")},
    }
    with zipfile.ZipFile(d / "stamp.zip", "w") as z:
        for k in manifest["files"]:
            z.write(d / k, k)
        z.writestr("manifest.json", json.dumps(manifest))
    report["package"] = sha(d / "stamp.zip")
    (d / "report.json").write_text(json.dumps(report, indent=2))
    return report


@app.get("/api/report/{id}")
def report(id: str):
    require(id in diagnostics()["reports"], "Relatório inexistente.")
    d = workspace() / id
    r = json.loads((d / "report.json").read_bytes())
    require(sha(d / "modified.png") == r["sha256"], "PNG corrompido.")
    return r


@app.get("/api/png/{id}")
def download(id: str):
    report(id)
    return FileResponse(
        workspace() / id / "modified.png", filename="MM-" + id[:8] + ".png"
    )


@app.get("/api/package/{id}")
def package(id: str):
    r = report(id)
    p = workspace() / id / "stamp.zip"
    require(sha(p) == r.get("package"), "Pacote inválido.")
    return FileResponse(p, filename="MM-stamp.zip")


@app.post("/api/simulate/{id}")
def simulate(id: str):
    r = report(id)
    d = workspace() / id
    result = {
        "mode": "Simulação local • zero bytes enviados",
        "files": {"stamp.zip": r["package"]},
        "bytes": package(id).path.stat().st_size,
        "remoteFree": None,
    }
    atomic(d / "simulation.json", json.dumps(result).encode())
    return result


@app.post("/api/ftp")
def ftp():
    c = config()
    require(c.ip, "Configure o IP privado.")
    try:
        with ftplib.FTP(timeout=4) as f:
            f.connect(c.ip, c.port)
            return {"message": "Saudação FTP recebida. Sem login nem transferência."}
    except ftplib.all_errors:
        raise HTTPException(400, "FTP indisponível.")


@app.get("/api/docs")
def docs():
    return {
        p.stem: p.read_text(encoding="utf8")
        for p in sorted((ROOT / "docs").glob("*.md"))
    }


app.mount("/", StaticFiles(directory=ROOT / "dist", html=True, check_dir=False))
