"""Contrato Python do seletor nativo, sem WSL, HD, jogo ou executáveis externos."""

import json
import os
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

# Um marcador por nível basta para testar ordem e cobertura do protocolo binário.
# A validação do cabeçalho DDS e dos blocos BC7 cabe à sonda C++.
WHITE, NAVY, TEST = [bytes(range(start, start + 9)) for start in (0, 10, 20)]
DDS_INPUTS = tuple(
    bytes([i]) * 148 + body for i, body in enumerate((WHITE, NAVY, TEST))
)
OUTPUT = WHITE + NAVY + TEST + NAVY + WHITE + NAVY


@pytest.fixture
def native(tmp_path, monkeypatch):
    if "LOCALAPPDATA" not in os.environ:
        monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    from backend import resources, runtime
    from backend.mm_pack import Baseline, digest
    from backend.providers import CompatibilityContext
    from scripts import check_native as script

    root = tmp_path / "workspace"
    root.mkdir()
    source = tmp_path / "source.ttpf"
    source.write_bytes(b"synthetic TTPF")
    report = root / "native-check.json"
    white, navy, test = DDS_INPUTS
    baseline = Baseline(
        script.sha(source), digest(b"copy"), digest(white), digest(test), digest(navy)
    )
    files = {script.DDS: test}
    ctx = CompatibilityContext("PPSA38500", "01.002.002", "13.60", "pkg", "test")
    read = Mock(return_value=(white, navy))
    probe = Mock(return_value=OUTPUT)
    source_hash = Mock(wraps=script.sha)

    def compile_probe(temp):
        assert temp.parent == root
        assert json.loads(report.read_bytes())["status"] == "running"
        (temp / "probe").write_bytes(b"temporary")
        return "/fake/probe"

    monkeypatch.setattr(script, "workspace", lambda: root)
    monkeypatch.setattr(script, "space", lambda *args: None)
    monkeypatch.setattr(script, "sha", source_hash)
    monkeypatch.setattr(script, "TEST_001", baseline)
    monkeypatch.setattr(script, "compile_probe", compile_probe)
    monkeypatch.setattr(script, "wsl", probe)
    monkeypatch.setattr(runtime, "context", lambda: ctx)
    monkeypatch.setattr(runtime, "validated", lambda folder: (b"pack", None, files))
    monkeypatch.setattr(runtime, "local_source", lambda: source)
    monkeypatch.setattr(resources, "read_originals", read)
    yield SimpleNamespace(
        run=script.main,
        source=source,
        source_hash=source_hash,
        report=report,
        read=read,
        probe=probe,
        files=files,
        key=script.DDS,
        digest=digest,
    )
    assert list(root.iterdir()) == [report]


def test_native_success(native):
    assert native.run() == 0
    native.probe.assert_called_once_with("/fake/probe", payload=b"".join(DDS_INPUTS))
    assert native.source_hash.call_count == 2
    data = json.loads(native.report.read_bytes())
    assert data["status"] == "verified"
    assert data["phases"] == ["before", "active", "after"]
    assert data["levels_per_entry"] == 9
    assert data["output_sha256"] == native.digest(OUTPUT)
    assert (
        data["source_before"]
        == data["source_after"]
        == native.digest(b"synthetic TTPF")
    )
    assert data["dds_sha256"] == {
        "original_1019": native.digest(DDS_INPUTS[0]),
        "original_674": native.digest(DDS_INPUTS[1]),
        "replacement_1019": native.digest(DDS_INPUTS[2]),
    }


def test_wrong_source_replaces_last_success_before_read(native):
    assert native.run() == 0
    native.read.reset_mock()
    native.probe.reset_mock()
    native.source.write_bytes(b"unexpected")
    assert native.run() == 1
    native.read.assert_not_called()
    native.probe.assert_not_called()
    data = json.loads(native.report.read_bytes())
    assert data["status"] == "failed"
    assert "inicial" in data["stage"]
    assert "output_sha256" not in data


@pytest.mark.parametrize("index", [0, 1, 2], ids=["white", "navy", "test"])
def test_unauthenticated_dds_never_reaches_probe(native, index):
    inputs = list(DDS_INPUTS)
    inputs[index] += b"x"
    native.read.return_value = tuple(inputs[:2])
    native.files[native.key] = inputs[2]
    assert native.run() == 1
    native.probe.assert_not_called()
    assert native.source_hash.call_count == 2
    assert json.loads(native.report.read_bytes())["status"] == "failed"


@pytest.mark.parametrize("chain", range(6))
def test_every_phase_rejects_a_changed_last_level(native, chain):
    bad = bytearray(OUTPUT)
    bad[(chain + 1) * len(WHITE) - 1] ^= 1
    native.probe.return_value = bytes(bad)
    assert native.run() == 1
    assert native.source_hash.call_count == 2
    assert json.loads(native.report.read_bytes())["status"] == "failed"


def test_source_change_during_cycle_is_detected(native):
    def replace_source(*args, **kwargs):
        native.source.write_bytes(b"changed during probe")
        return OUTPUT

    native.probe.side_effect = replace_source
    assert native.run() == 1
    data = json.loads(native.report.read_bytes())
    assert data["status"] == "failed"
    assert "final" in data["stage"]


def test_reader_error_does_not_expose_paths(native, capsys):
    native.read.side_effect = OSError(f"private-marker {native.source}")
    assert native.run() == 1
    native.probe.assert_not_called()
    assert native.source_hash.call_count == 2
    out = capsys.readouterr()
    log = native.report.read_text(encoding="utf-8")
    assert "private-marker" not in log + out.out + out.err
    assert json.loads(log)["status"] == "failed"
