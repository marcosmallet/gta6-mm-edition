import hashlib
import ipaddress
import os
import shutil
from pathlib import Path

from fastapi import HTTPException
from pydantic import BaseModel

DATA_HOME = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share")
HOME = Path(os.environ.get("MM_HOME") or DATA_HOME / "MMStudio")
CLI = DATA_HOME / "MMStudio/tools/openrage-0.2.0-windows-x64/openrage-cli.exe"
DIGEST = "c7127f427186d46f6305067300f6919a750cae30e88f8466ba8402db4cbb68b1"
CONFIG = HOME / "settings.json"


class Config(BaseModel):
    source: str = ""
    workspace: str = str(HOME / "workspace")
    exe: str = ""
    cli: str = str(CLI)
    title: str = "PPSA38500"
    version: str = "01.002.002"
    platform: str = "PS5"
    ip: str = ""
    port: int = 2121
    approved: bool = False


def require(ok, msg):
    if not ok:
        raise HTTPException(400, msg)


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def config():
    return (
        Config.model_validate_json(CONFIG.read_bytes()) if CONFIG.exists() else Config()
    )


def local(value):
    p = Path(value)
    require(
        p.is_absolute() and len(p.drive) == 2 and ":" not in str(p)[2:],
        "Use um caminho local absoluto.",
    )
    p = p.resolve()
    require(len(p.drive) == 2, "Caminho remoto.")
    return p


def source():
    p = local(config().source)
    require(p.is_dir() and os.access(p, os.R_OK), "Origem indisponível. Confira o HD.")
    return p


def space(p, n=0):
    require(
        shutil.disk_usage(p).free > n + 64 * 1024**2,
        "Espaço insuficiente. Reserve mais 64 MiB.",
    )


def prepare(c):
    w = local(c.workspace)
    require(
        w.name.lower() in ("workspace", "mmstudio-data") and w.parent.exists(),
        "Use uma pasta dedicada workspace ou MMStudio-data em unidade disponível.",
    )
    for k in ["OneDrive", "OneDriveConsumer", "OneDriveCommercial"]:
        if os.getenv(k):
            require(
                not w.is_relative_to(Path(os.environ[k]).resolve()),
                "Escolha uma pasta fora do OneDrive.",
            )
    if c.source:
        s = local(c.source)
        require(
            s.is_dir() and os.access(s, os.R_OK) and s != Path(s.anchor),
            "Escolha uma pasta legível do jogo.",
        )
        require(
            not s.is_relative_to(w)
            and not w.is_relative_to(s)
            and not HOME.resolve().is_relative_to(s),
            "Origem e dados devem estar separados.",
        )
        if c.exe:
            e = local(c.exe)
            require(
                e.is_relative_to(s)
                and e.is_file()
                and e.name.lower() in ("eboot.bin", "eboot.elf")
                and os.access(e, os.R_OK),
                "Informe o eboot.bin ou eboot.elf da origem PS5.",
            )
    else:
        require(not c.exe, "Informe a origem primeiro.")
    require(
        c.platform == "PS5"
        and c.title == "PPSA38500"
        and c.version in ("01.002.001", "01.002.002"),
        "Perfil local disponível para PS5 PPSA38500 01.002.001 ou 01.002.002.",
    )
    if c.ip:
        try:
            ip = ipaddress.IPv4Address(c.ip)
        except ValueError:
            raise HTTPException(400, "IP inválido.")
        require(
            any(
                ip in ipaddress.ip_network(n)
                for n in ("192.168.0.0/16", "10.0.0.0/8", "172.16.0.0/12")
            )
            and 0 < c.port < 65536,
            "Use IP privado e porta válida.",
        )
    local(c.cli)
    space(w.parent)
    require(
        not w.exists() or (w / ".mm").is_file() or not any(w.iterdir()),
        "Selecione uma pasta vazia.",
    )
    w.mkdir(exist_ok=True)
    (w / ".mm").touch(exist_ok=True)
    return w


def workspace():
    w = local(config().workspace)
    require(
        (w / ".mm").is_file(),
        "Workspace indisponível. Reconecte o HD ou configure outro destino.",
    )
    return w


def save(c):
    HOME.mkdir(parents=True, exist_ok=True)
    c.version = {"1.002.001": "01.002.001", "1.002.002": "01.002.002"}.get(
        c.version, c.version
    )
    if CONFIG.exists() and config().version != c.version:
        c.approved = False
    prepare(c)
    atomic(CONFIG, c.model_dump_json().encode())


def atomic(p, data):
    import tempfile

    require(not p.is_symlink(), "Link inválido.")
    with tempfile.NamedTemporaryFile(dir=p.parent, delete=False) as f:
        f.write(data)
    import time

    temp = Path(f.name)
    try:
        for n in range(8):
            try:
                temp.replace(p)
                return
            except PermissionError:
                if n == 7:
                    raise
                time.sleep(0.05 * (n + 1))
    finally:
        temp.unlink(missing_ok=True)
