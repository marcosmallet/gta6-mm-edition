"""Consistência dos documentos de estado (CHANGELOG, STATUS, NEXT_STEPS).

Impede que os três documentos voltem a ficar obsoletos em relação aos
ciclos de desenvolvimento: exige marcadores do estado atual, links
internos resolvidos e nenhuma data de "estado atual" anterior à última
entrada do CHANGELOG. Não eleva evidência alguma; só confere texto.
"""

from __future__ import annotations

import re
from pathlib import Path

REQUIRED_MARKERS: dict[str, tuple[str, ...]] = {
    "CHANGELOG.md": (
        "Material Studio",
        "Pack v2",
        "Texture Bridge",
        "muse/mm-texture-bridge",
    ),
    "docs/STATUS.md": (
        "PPSA38500",
        "01.002.002",
        "entrada 1019",
        "674",
        "native_ready=false",
        "MUSE_PROGRESS.md",
    ),
    "docs/NEXT_STEPS.md": (
        "4215264C",
        "MaskFlags",
        "ShadowMountPlus",
        "kraken-mount",
        "DEVELOPMENT_BACKLOG.md",
    ),
}

_DATE_RE = re.compile(r"(\d{2})/(\d{2})/(\d{4})")
_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")


def _dates(text: str) -> list[tuple[int, int, int]]:
    return [(int(y), int(m), int(d)) for d, m, y in _DATE_RE.findall(text)]


def check_docs(root: Path) -> dict:
    """Retorna {ok, problems} para os documentos sob ``root``."""
    problems: list[str] = []
    texts: dict[str, str] = {}
    for rel, markers in REQUIRED_MARKERS.items():
        path = root / rel
        if not path.is_file():
            problems.append(f"{rel}: arquivo ausente")
            continue
        text = path.read_text(encoding="utf-8")
        texts[rel] = text
        for marker in markers:
            if marker not in text:
                problems.append(f"{rel}: marcador ausente: {marker}")
        for target in _LINK_RE.findall(text):
            if target.startswith(("http://", "https://", "#", "mailto:")):
                continue
            clean = target.split("#", 1)[0]
            if clean and not (path.parent / clean).exists():
                problems.append(f"{rel}: link interno quebrado: {target}")

    changelog_dates = _dates(texts.get("CHANGELOG.md", ""))
    status_dates = _dates(texts.get("docs/STATUS.md", ""))
    if changelog_dates and status_dates and max(status_dates) < max(changelog_dates):
        problems.append(
            "docs/STATUS.md: data de estado anterior à última entrada do CHANGELOG.md"
        )
    return {"ok": not problems, "problems": problems}
