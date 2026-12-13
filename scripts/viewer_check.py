"""Verificação opcional e offline com a distribuição Windows x64 do TTPF Viewer."""

import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory

from backend.rage import cli, verified_probe
from backend.settings import atomic, sha, space

from .audit_shirt import collect, compare, levels
from .copy_assets import LOG, ROOT
from .probe_color import REL
from .probe_outline import run

VIEWER_SHA = "a36b2d9477ff15c43d723f3efbd88e91baa538b47f6584f8e941259fa78af25d"


def verify_listing(text):
    for idx in (674, 1019):
        if not re.search(
            rf"^#{idx}\s+1024x1024\s+BC7_UNORM_SRGB\s+64 KB\s+tiles\s+ok\s*$",
            text,
            re.MULTILINE,
        ):
            raise ValueError("Formato ou resolução divergente no segundo leitor.")


def main():
    report, info = verified_probe(True)
    if not report:
        raise ValueError("Falta o ensaio RGB.")
    exe = LOG / "ttpf-viewer-0.6.0.exe"
    if exe.resolve() != exe or sha(exe) != VIEWER_SHA:
        raise ValueError("Verifique a distribuição do TTPF Viewer.")
    folder = report.parent
    space(folder, 3 * info["originalBytes"])
    receipt = folder / "viewer-check.json"
    atomic(receipt, b'{"status":"incomplete"}')
    checks = []
    details = {}
    for name, file, key in [
        ("original", ROOT / REL, "originalSHA256"),
        ("test", folder / "test.ttpf", "copySHA256"),
    ]:
        print(name, flush=True)
        if file.resolve() != file or sha(file) != info[key]:
            raise ValueError("Pacote divergente.")
        verify_listing(run(exe, folder, "list", file))
        with TemporaryDirectory(dir=folder, prefix="cross-") as tmp:
            dest = Path(tmp) / "viewer"
            dest.mkdir()
            print(run(exe, folder, "extract", file, dest, "--dds")[-200:], flush=True)
            for idx in (674, 1019):
                run(
                    cli(),
                    folder,
                    "ttpf",
                    "export",
                    file,
                    Path(tmp) / "rage",
                    "--format",
                    "dds",
                    "--index",
                    idx,
                )
                a = Path(tmp) / "rage" / f"{idx}.dds"
                b = dest / f"{idx}.dds"
                details[f"{name}-{idx}"] = {
                    "openrage": sha(a),
                    "viewer": sha(b),
                    "levels": levels(a.read_bytes()),
                }
                if sha(a) != sha(b) or levels(a.read_bytes()) != levels(b.read_bytes()):
                    raise ValueError(f"Divergência DDS em {name} {idx}")
            checks.append(collect(dest, 1716))
    result = compare(*checks)
    result.update(
        {
            "viewer": VIEWER_SHA,
            "details": details,
            "originalSHA256": info["originalSHA256"],
            "copySHA256": info["copySHA256"],
        }
    )
    atomic(
        receipt,
        json.dumps(result, sort_keys=True, indent=2).encode(),
    )
    print(result["changed"])


if __name__ == "__main__":
    main()
