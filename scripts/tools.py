import hashlib
import os
import shutil
import urllib.request
import zipfile
from pathlib import Path

root = Path(os.environ["LOCALAPPDATA"]) / "MMStudio/tools"
root.mkdir(exist_ok=True, parents=True)
name = "openrage-0.2.0-windows-x64"
archive = root / "or.zip"
if not archive.exists():
    with (
        urllib.request.urlopen(
            "https://github.com/ragetools/openrage/releases/download/v0.2.0/"
            + name
            + ".zip",
            timeout=90,
        ) as r,
        archive.open("wb") as f,
    ):
        shutil.copyfileobj(r, f)
with archive.open("rb") as f:
    if (
        hashlib.file_digest(f, "sha256").hexdigest()
        != "0633b85f68acd25ee7643c19adfbb73c0c30a5cf9fac6d1a364e8dc1305926fa"
    ):
        raise SystemExit("SHA-256 incorreto. Verifique " + str(archive))
with zipfile.ZipFile(archive) as z:
    for i in z.namelist():
        if i.startswith(name + "/gta6_names/") or i in [
            name + "/" + x
            for x in ["openrage-cli.exe", "LICENSE", "LICENSE-third-party.md"]
        ]:
            z.extract(i, root)
print("OpenRage CLI 0.2.0 verificado")
