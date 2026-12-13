"""Analisa somente os arquivos concluídos da seleção FTP, em série."""

import json
import sqlite3
import time
from collections import Counter
from contextlib import closing

from fastapi import HTTPException

from backend import catalog, rage
from backend.settings import atomic, source, workspace

from .copy_assets import FILES, LOG, ROOT


def inspect_file(relative):
    kind = "info" if relative.endswith(".ttpf") else "list"
    result = rage.inspect(rage.Request(origin=relative, action=kind))
    key = json.dumps([str((ROOT / relative).resolve()), ""])
    report = {"total": result["total"]}
    with closing(sqlite3.connect(workspace() / "archives.sqlite")) as db:
        entries = db.execute("SELECT data FROM entries WHERE k=?", (key,))
        formats = Counter()
        sizes = Counter()
        hits = []
        named = 0
        for row in entries:
            data = json.loads(row[0])
            formats[data["kind"]] += 1
            sizes[data.get("resolution", "?")] += 1
            name = data.get("name") or ""
            named += bool(name)
            if any(
                s in name.lower()
                for s in (
                    "vicecity",
                    "vice_city",
                    "vice city",
                    "outline",
                    "tshirt",
                    "shirtcrewneck",
                    "shirtshort",
                    "jason",
                )
            ):
                hits.append(data)
        report.update(named=named, formats=formats, resolutions=sizes, candidates=hits)
    return report


def analyze(watch=False):
    path = LOG / "analysis.json"
    reports = {}
    while True:
        if source() != ROOT.resolve():
            raise ValueError("Origem alterada.")
        done = json.loads((LOG / "manifest.json").read_bytes())["verified"]
        for name in FILES:
            if name not in done or name in reports:
                continue
            try:
                report = inspect_file(name)
            except HTTPException as exc:
                report = {"error": str(exc.detail)[:500]}
            reports[name] = report
            print(
                name,
                report.get("total"),
                report.get("named"),
                len(report.get("candidates", [])),
                report.get("error", "")[:180],
                flush=True,
            )
            atomic(path, json.dumps(reports, indent=2).encode())
            if not catalog.status()["running"]:
                catalog.scan()
        if not watch or len(reports) == len(FILES):
            break
        time.sleep(15)
    while catalog.status()["running"]:
        time.sleep(0.5)
    print(catalog.status())


if __name__ == "__main__":
    import sys

    analyze("--watch" in sys.argv)
