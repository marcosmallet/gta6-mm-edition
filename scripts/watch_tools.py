"""Consulta opcional de metadados públicos. Nenhum dado do perfil é enviado."""

import argparse
import base64
import json
import re
from datetime import UTC, datetime

import httpx

from backend.evidence import REGISTRY
from backend.settings import atomic, space, workspace

CATALOG = "Ahmet-Dedeler/awesome-gta6-reverse-engineering"
PROJECTS = sorted(
    {
        CATALOG,
        "TheoBIET/OpenVI",
        "cyberpulse2077/OpenSix",
        "dhannyell/chomp",
        "ZiZc3/VI-Patch",
        "NotHGM/gta6-hash-database",
        *("/".join(e["url"].split("/")[3:5]) for e in REGISTRY),
    }
)
TRACK = {"drakmor/ShadowMountPlus": [239, 237, 245], "quer3q/kraken-mount": [130]}
LINKS = re.compile(r"https://github\.com/([\w-]+/[\w.-]+)")
TOPIC = re.compile(
    r"texture|wardrobe|material|gl[bt]f?|garment|outfit|ttpf|uv\b|streaming|PS5|PPSA38500",
    re.IGNORECASE,
)


def summarize(kind, data):
    if kind == "readme":
        raw = base64.b64decode(data["content"])
        repos = {
            repo.removesuffix(".git")
            for repo in LINKS.findall(raw.decode("utf8", "replace"))
        }
        return {"sha": data["sha"], "projects": sorted(repos)}
    if kind == "commits":
        return [
            {"sha": v["sha"], "date": v["commit"]["committer"]["date"]} for v in data
        ]
    if kind == "releases":
        return [{"tag": v["tag_name"][:100], "date": v["published_at"]} for v in data]
    if kind.startswith("issues/"):
        data = [data]
    return [
        {
            "number": v["number"],
            "title": v["title"][:180],
            "state": v["state"],
            "updated": v["updated_at"],
        }
        for v in data
        if "pull_request" not in v
        and (kind.startswith("issues/") or TOPIC.search(v["title"]))
    ]


def collect(client, projects, previous, now):
    stored = previous.copy()
    changes, errors, seen = [], [], set()
    stopped = False
    for project in dict.fromkeys(projects):
        if project not in PROJECTS:
            raise ValueError("Projeto fora da lista pública.")
        for kind in [
            "readme",
            "commits",
            "releases",
            *[f"issues/{n}" for n in TRACK.get(project, [])],
            "issues",
        ]:
            key = f"{project}/{kind}"
            old = previous.get(key)
            if stopped:
                errors.append(key + " · limite da API")
                continue
            endpoint = f"https://api.github.com/repos/{key}"
            headers = {"If-None-Match": old["etag"]} if old and old.get("etag") else {}
            params = {
                "issues": {"state": "all", "sort": "updated", "per_page": 20},
                "releases": {"per_page": 3},
                "commits": {"per_page": 3},
            }.get(kind, {})
            try:
                res = client.get(endpoint, headers=headers, params=params)
                stopped = (
                    res.status_code in (403, 429)
                    or int(res.headers.get("x-ratelimit-remaining", "60")) <= 1
                )
                if res.status_code == 304 and old:
                    stored[key] = old | {"checked_at": now}
                    continue
                res.raise_for_status()
                value = summarize(kind, res.json())
                if kind == "readme" and project != CATALOG:
                    value.pop("projects")
            except (
                httpx.HTTPError,
                ValueError,
                TypeError,
                KeyError,
                AttributeError,
            ) as exc:
                errors.append(
                    key
                    + " · "
                    + (
                        str(exc.response.status_code)
                        if isinstance(exc, httpx.HTTPStatusError)
                        else type(exc).__name__
                    )
                )
                continue
            stored[key] = {
                "etag": res.headers.get("etag"),
                "checked_at": now,
                "data": value,
            }
            if old and old["data"] == value:
                continue
            event = {
                "repo": project,
                "type": kind,
                "state": "atualização" if old else "primeira leitura",
            }
            if kind == "readme" and project == CATALOG and old:
                event["new_projects"] = sorted(
                    set(value["projects"]) - set(old["data"]["projects"])
                )
            if kind.startswith("issues"):
                old_items = old["data"] if old else []
                ids = [
                    v["number"]
                    for v in value
                    if v not in old_items and (project, v["number"]) not in seen
                ]
                if not ids:
                    continue
                event["issues"] = ids
                seen.update((project, n) for n in ids)
            changes.append(event)
    return {
        "checked_at": now,
        "evidence_level": "F",
        "changes": changes,
        "errors": errors,
        "sources": stored,
    }


def markdown(report):
    lines = [
        "# M&M · observações públicas",
        report["checked_at"],
        "Nível F. Revisão humana pendente.",
        "",
    ]
    for row in report["changes"]:
        lines.append(f"- {row['repo']} · {row['type']} · {row['state']}")
        lines.extend("  - " + p for p in row.get("new_projects", []))
        lines.extend(
            f"  - https://github.com/{row['repo']}/issues/{n}"
            for n in row.get("issues", [])
        )
    lines.extend("- Consulta incompleta · " + err for err in report["errors"])
    if not report["changes"] and not report["errors"]:
        lines.append("Sem alteração nas fontes consultadas.")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("projects", nargs="*", help="owner/repo da lista de fontes")
    args = parser.parse_args()
    projects = args.projects or [CATALOG, "holdmysocks/SixNG", "ragetools/openrage"]
    if set(projects) - set(PROJECTS):
        parser.error("Fontes disponíveis · " + ", ".join(PROJECTS))
    root = workspace()
    space(root, 4 * 1024**2)
    path = root / "mm-watch.json"
    if path.resolve() != path or (path.exists() and path.stat().st_size > 2 * 1024**2):
        parser.error("Histórico inválido.")
    old = json.loads(path.read_bytes())["sources"] if path.exists() else {}
    with httpx.Client(
        timeout=12,
        follow_redirects=False,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "MM-Studio-public-watch",
        },
    ) as client:
        report = collect(client, projects, old, datetime.now(UTC).isoformat())
    summary = markdown(report)
    atomic(path, json.dumps(report, ensure_ascii=False, indent=2).encode())
    atomic(root / "mm-watch.md", summary.encode())
    print(summary)
    if report["errors"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
