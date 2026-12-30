"""Testes de consistência documental, com fixtures sintéticas."""

from pathlib import Path

from backend.docs_consistency import REQUIRED_MARKERS, check_docs

ROOT = Path(__file__).resolve().parents[1]


def _write_fixture(root: Path, *, status_date: str = "17/12/2026") -> None:
    (root / "docs").mkdir(parents=True)
    for rel, markers in REQUIRED_MARKERS.items():
        body = "\n".join(markers)
        extra = ""
        if rel == "CHANGELOG.md":
            extra = "\n## 17/12/2026 · ciclo\n"
        if rel == "docs/STATUS.md":
            extra = f"\n# Estado em {status_date}\n[progresso](MUSE_PROGRESS.md)\n"
            (root / "docs" / "MUSE_PROGRESS.md").write_text("x", encoding="utf-8")
        if rel == "docs/NEXT_STEPS.md":
            extra = "\n[backlog](DEVELOPMENT_BACKLOG.md)\n"
            (root / "docs" / "DEVELOPMENT_BACKLOG.md").write_text("x", encoding="utf-8")
        (root / rel).write_text(body + extra, encoding="utf-8")


def test_repository_docs_are_consistent():
    report = check_docs(ROOT)
    assert report == {"ok": True, "problems": []}


def test_fixture_docs_pass(tmp_path):
    _write_fixture(tmp_path)
    assert check_docs(tmp_path)["ok"]


def test_missing_marker_is_reported(tmp_path):
    _write_fixture(tmp_path)
    status = tmp_path / "docs" / "STATUS.md"
    status.write_text(status.read_text(encoding="utf-8").replace("674", "000"), encoding="utf-8")
    report = check_docs(tmp_path)
    assert not report["ok"]
    assert any("674" in p for p in report["problems"])


def test_stale_status_date_is_reported(tmp_path):
    _write_fixture(tmp_path, status_date="12/12/2026")
    report = check_docs(tmp_path)
    assert any("anterior" in p for p in report["problems"])


def test_broken_internal_link_is_reported(tmp_path):
    _write_fixture(tmp_path)
    nxt = tmp_path / "docs" / "NEXT_STEPS.md"
    nxt.write_text(nxt.read_text(encoding="utf-8") + "\n[x](NAO_EXISTE.md)\n", encoding="utf-8")
    report = check_docs(tmp_path)
    assert any("NAO_EXISTE.md" in p for p in report["problems"])


def test_missing_file_is_reported(tmp_path):
    report = check_docs(tmp_path)
    assert not report["ok"]
    assert len(report["problems"]) == len(REQUIRED_MARKERS)
