import io
import json
import struct
import zipfile
from dataclasses import replace

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from backend import runtime
from backend.main import app
from backend.mm_pack import (
    AUDIT,
    CREATED,
    DDS,
    HASHES,
    MANIFEST,
    PREFIX,
    ROLLBACK,
    TEST_001,
    Baseline,
    ManifestValidator,
    PackBuilder,
    TextureOverrideManifest,
    canonical,
    digest,
    inspect_dds,
    validate_audit,
)
from backend.providers import (
    CompatibilityContext,
    SimulatorRuntimeProvider,
    LeonidaIdProvider,
    NsfsProvider,
    ScriptHookProvider,
)
from backend.resources import BLUE, WHITE, ResourceAdapter, etpf_check
from scripts.audit_shirt import mip_blocks
from scripts.viewer_check import verify_listing

CTX = CompatibilityContext(
    "PPSA38500", "01.002.002", "13.60", "pkg", "SSD M.2", "1.7beta12"
)
SOURCE = b"synthetic baseline"
ROOT_HASH = digest(SOURCE)


def synthetic_dds(tone=255):
    # BC7 modo 6. Cada bloco de 4 × 4 usa dois extremos iguais e índices zero.
    def block(color):
        bits = 64
        for i, v in enumerate(color):
            bits |= ((v >> 1) * 129) << (7 + i * 14)
        bits |= (color[3] & 1) * 3 << 63
        return bits.to_bytes(16, "little")

    d = bytearray(148)
    d[:4] = b"DDS "
    struct.pack_into("<7I", d, 4, 124, 0xA1007, 1024, 1024, 1048576, 0, 9)
    struct.pack_into("<II4s", d, 76, 32, 4, b"DX10")
    struct.pack_into("<I", d, 108, 0x401008)
    struct.pack_into("<5I", d, 128, 99, 3, 0, 1, 0)
    image = Image.new("L", (256, 256))
    draw = ImageDraw.Draw(image)
    draw.rectangle((52, 57, 203, 199), fill=1)
    draw.text((128, 128), "M&M TEST 001", anchor="mm", fill=2)
    colors = [
        block(x) for x in ((0, 0, 0, 0), (tone, 39, 113, 255), (tone, 255, 255, 255))
    ]
    for i in range(9):
        n = 256 >> i
        d.extend(
            b"".join(
                colors[v]
                for v in image.resize((n, n), Image.Resampling.NEAREST).tobytes()
            )
        )
    return bytes(d)


@pytest.fixture(scope="module")
def originals():
    # Cores distintas em cada nível, sem recorrer à CLI ou ao HD.
    return synthetic_dds(32), synthetic_dds(64)


@pytest.fixture(scope="module")
def fixture(originals):
    dds = synthetic_dds()
    baseline = Baseline(
        ROOT_HASH,
        digest(b"copy"),
        digest(originals[0]),
        digest(dds),
        digest(originals[1]),
    )
    builder = PackBuilder(baseline, CREATED)
    raw = builder.build(dds)
    return builder, raw, ManifestValidator(builder).validate(raw)


@pytest.fixture
def sim(fixture, tmp_path, originals):
    original = tmp_path / "original.ttpf"
    original.write_bytes(SOURCE)
    root = tmp_path / "workspace"
    root.mkdir()
    return SimulatorRuntimeProvider(
        CTX,
        ManifestValidator(fixture[0]),
        original,
        root,
        reader=lambda path, folder: originals,
    )


def rewrite(files, extra=None):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as z:
        for k, v in (
            files | {HASHES: canonical({k: digest(v) for k, v in files.items()})}
        ).items():
            info = zipfile.ZipInfo(PREFIX + k)
            info.create_system = 3
            info.external_attr = 0o100600 << 16
            z.writestr(info, v)
        if extra:
            z.writestr(extra, b"bad")
    return data.getvalue()


def test_schema_roundtrip(fixture):
    raw = fixture[2][MANIFEST]
    parsed = TextureOverrideManifest.model_validate_json(raw)
    assert canonical(parsed.model_dump()) == raw
    assert not parsed.contains_personal_media
    assert parsed.provenance.startswith("M&M TEST 001")


@pytest.mark.parametrize(
    "field,value",
    [
        ("title_id", "PPSA00000"),
        ("game_versions", ["01.002.001"]),
        ("contains_personal_media", True),
        ("texture_hash", "670891C1CAFD29E3"),
        ("entry_index", 674),
        ("source_sha256", "0" * 64),
        ("mip_count", 8),
        ("format", "BC7_UNORM"),
        ("color_space", "linear"),
        ("width", 256),
        ("height", 256),
        ("print_bounds", [0, 0, 1024, 1024]),
        ("schema_version", 2),
        ("source_tTPF_path", "../other.ttpf"),
        ("created_at", "2000-01-01T00:00:00Z"),
        ("extra_key", "ignored"),
    ],
)
def test_manifest_mismatch(fixture, field, value):
    b, _, f = fixture
    altered = canonical(json.loads(f[MANIFEST]) | {field: value})
    with pytest.raises(ValueError):
        ManifestValidator(b).validate(rewrite(f | {MANIFEST: altered}))


def test_fixture_and_alpha(fixture):
    audit = json.loads(fixture[2][AUDIT])
    assert audit["texture"]["alpha"]["bounds"] == [208, 228, 816, 800]
    assert audit["texture"]["alpha"]["transparent"] > 0
    assert [m["height"] for m in audit["texture"]["mips"]] == [
        1024,
        512,
        256,
        128,
        64,
        32,
        16,
        8,
        4,
    ]
    assert all(m["width"] == m["height"] for m in audit["texture"]["mips"])
    assert audit["navyEntry"] == 674 and audit["changed"] == ["1019.dds"]


def test_reject_alpha_leak(fixture):
    d = bytearray(fixture[2][DDS])
    start = 148 + (256 * 64 + 64) * 16
    d[148:164] = d[start : start + 16]
    with pytest.raises(ValueError, match="Alfa"):
        inspect_dds(bytes(d))


def test_no_untrusted_art(fixture):
    with pytest.raises(ValueError):
        PackBuilder(TEST_001, CREATED).build(fixture[2][DDS])


@pytest.mark.parametrize(
    "field,value",
    [
        ("changed", ["1019.dds", "674.dds"]),
        ("navySHA256", "invalid"),
        ("unchanged", 1714),
        ("total", 1715),
    ],
)
def test_audit_immutable(fixture, field, value):
    b, _, f = fixture
    audit = json.loads(f[AUDIT])
    validate_audit(audit, b.trust)
    with pytest.raises(ValueError):
        validate_audit(audit | {field: value}, b.trust)


@pytest.mark.parametrize(
    "evil", ["../x", "/absolute", "mm-pack/../../other", "C:\\evil"]
)
def test_traversal(fixture, evil):
    with pytest.raises(ValueError, match="Caminho"):
        ManifestValidator(fixture[0]).validate(rewrite(fixture[2], evil))


@pytest.mark.parametrize("entry", [DDS, ROLLBACK, MANIFEST, AUDIT])
def test_rehashed_corruption(fixture, entry):
    b, _, f = fixture
    with pytest.raises(ValueError):
        ManifestValidator(b).validate(rewrite(f | {entry: f[entry][:-1] + b"!"}))


def test_reproducible(fixture):
    b, raw, f = fixture
    assert raw == b.build(f[DDS])
    assert canonical(json.loads(f[AUDIT])) == f[AUDIT]
    assert json.loads(f[ROLLBACK])["expected_original_sha256"] == ROOT_HASH
    with pytest.raises(ValueError):
        ManifestValidator(b).validate(raw[:-64])


def test_success_and_cleanup(fixture, sim):
    before = set(sim.root.parent.rglob("*"))
    assert sim.resolve(1019) == sim.expected.original_dds
    result = sim.run(fixture[1])
    assert result["events"] == ["idle", "staged", "active", "inactive", "verified"]
    assert result["original_before"] == result["original_after"] == ROOT_HASH
    assert result["rollback"]["final_verification_status"] == "verified"
    assert result["rollback"]["staged_files"] == []
    report = result["resource_check"]
    assert report["source"] == "synthetic" and report["rollback_verified"]
    assert [m["bytes"] for m in report["mips"]] == [(1024 >> i) ** 2 for i in range(9)]
    assert [m["sha256"] for m in report["mips"]] == [
        m["sha256"] for m in json.loads(fixture[2][AUDIT])["texture"]["mips"]
    ]
    assert set(sim.root.parent.rglob("*")) == before
    assert sim.source.read_bytes() == SOURCE


def test_mismatch_before_stage(fixture, sim):
    sim.source.write_bytes(b"changed")
    with pytest.raises(ValueError, match="SHA-256"):
        sim.stage(fixture[1])
    assert not list(sim.root.iterdir())


def test_mismatch_after_activation(fixture, sim):
    sim.stage(fixture[1])
    sim.activate()
    sim.source.write_bytes(b"changed")
    sim.deactivate()
    assert not sim.verify_rollback()
    assert sim.status() == "failed" and sim.source.read_bytes() == b"changed"


def test_failed_activation_cleans_up(fixture, sim, monkeypatch):
    def fail():
        raise ValueError("forced")

    monkeypatch.setattr(sim, "activate", fail)
    with pytest.raises(ValueError, match="forced"):
        sim.run(fixture[1])
    assert not list(sim.root.iterdir())


def test_order_and_wrong_version(fixture, sim):
    with pytest.raises(ValueError):
        sim.activate()
    sim.context = replace(CTX, game_version="01.002.001")
    with pytest.raises(ValueError):
        sim.stage(fixture[1])


@pytest.mark.parametrize(
    "adapter",
    [
        LeonidaIdProvider,
        NsfsProvider,
        ScriptHookProvider,
    ],
)
def test_ps5_providers_not_blocked(adapter, fixture):
    p = adapter()
    result = p.probe_compatibility(CTX)
    assert (
        not result.supported
        and result.status == "Experimental"
        and result.blocking_conditions
    )
    # Sem bloqueio programado: os métodos retornam o estado atual
    # (integração ainda não implementada) em vez de levantar erro.
    assert p.activate() is None
    assert p.deactivate() is None
    assert p.validate_pack(fixture[1]) == {}
    assert p.stage(fixture[1]) is None
    assert p.verify_rollback() is False


def test_unknown_matrix():
    p = NsfsProvider()
    assert p.probe_compatibility(replace(CTX, firmware="?")).status == "Unknown"
    assert not p.probe_compatibility(replace(CTX, shadowmount="future")).supported


def test_viewer_listing():
    line = "#{}   1024x1024  BC7_UNORM_SRGB   64 KB  tiles  ok"
    verify_listing(line.format(674) + "\n" + line.format(1019))
    with pytest.raises(ValueError):
        verify_listing(line.format(1019))


def test_wrong_etpf(tmp_path):
    p = tmp_path / "source"
    p.write_bytes(bytes(16))
    with pytest.raises(ValueError):
        etpf_check(p, {})


def test_simulator_http(monkeypatch, fixture, sim):
    monkeypatch.setattr(runtime, "workspace", lambda: sim.root)
    monkeypatch.setattr(runtime, "context", lambda: CTX)
    monkeypatch.setattr(runtime, "read_originals", sim.reader)
    monkeypatch.setattr(runtime, "cli", lambda: None)
    monkeypatch.setattr(runtime, "local_source", lambda: sim.source)
    monkeypatch.setattr(runtime, "TEST_001", fixture[0].trust)
    (sim.root / "MM-TEST-001-v1.zip").write_bytes(fixture[1])
    with TestClient(app) as client:
        assert client.get("/api/runtime").json()["ready"]
        result = client.post("/api/runtime/simulate", json={}).json()
        assert result["provider"] == "simulator" and result["events"][-1] == "verified"
        assert json.loads((sim.root / "runtime-last.json").read_bytes()) == result
        assert client.post("/api/runtime/deploy", json={}).status_code in (404, 405)


def test_no_fallback():
    with TestClient(app) as client:
        for payload in (
            {"provider": "nsfs"},
            {"provider": "leonidaid"},
            {"provider": "shvi"},
            {"path": "foo"},
        ):
            assert client.post("/api/runtime/simulate", json=payload).status_code == 422


def test_writes_confined_to_temp(sim, fixture, monkeypatch, tmp_path):
    import io
    import os
    from pathlib import Path

    old_open = io.open
    old_mkdir = os.mkdir
    old_low = os.open

    def verified_open(path, mode="r", *args, **kw):
        if any(flag in mode for flag in "wax+"):
            assert Path(path).resolve().is_relative_to(tmp_path)
        return old_open(path, mode, *args, **kw)

    def verified_low(path, flags, *args, **kw):
        if flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC):
            assert Path(path).resolve().is_relative_to(tmp_path)
        return old_low(path, flags, *args, **kw)

    def verified_mkdir(path, *args, **kw):
        assert Path(path).resolve().is_relative_to(tmp_path)
        return old_mkdir(path, *args, **kw)

    monkeypatch.setattr(io, "open", verified_open)
    monkeypatch.setattr(os, "open", verified_low)
    monkeypatch.setattr(os, "mkdir", verified_mkdir)
    sim.run(fixture[1])


@pytest.mark.parametrize(
    "conflict",
    [
        {"observed_version": "01.002.001"},
        {"observed_version": ""},
        {"title_id": "PPSA00000"},
    ],
)
def test_profile_conflict(fixture, sim, conflict, monkeypatch):
    sim.context = replace(CTX, **conflict)
    monkeypatch.setattr(runtime, "context", lambda: sim.context)
    monkeypatch.setattr(runtime, "cli", lambda: None)
    monkeypatch.setattr(runtime, "workspace", lambda: sim.root)
    monkeypatch.setattr(
        runtime, "validated", lambda root: (fixture[1], sim.validator, fixture[2])
    )
    monkeypatch.setattr(runtime, "local_source", lambda: sim.source)
    assert runtime.summary()["ready"] is False
    with pytest.raises(ValueError):
        sim.stage(fixture[1])


def test_interrupted_viewer_fail_closed(tmp_path):
    from scripts.build_mm_pack import check_viewer

    receipt = tmp_path / "report.json"
    assert check_viewer(receipt, {}) is False
    receipt.write_text('{"status":"incomplete"}')
    with pytest.raises(ValueError, match="incompleta"):
        check_viewer(receipt, {})


@pytest.mark.parametrize(
    "bad",
    [
        {"title": "PPSA00000"},
        {"version": "01.002.001"},
        {"path": "decorations_3_3.ttpf"},
        {"entry": 674},
        {"entry": 1019.0},
        {"item": BLUE.item},
        {"texture": BLUE.texture},
    ],
)
def test_exact_texture_key(sim, fixture, bad):
    sim.stage(fixture[1])
    sim.activate()
    with pytest.raises(ValueError, match="fora do perfil"):
        sim.adapter.level(replace(WHITE, **bad), 0)
    sim.deactivate()
    assert sim.verify_rollback()


def test_selection_all_phases(fixture, originals):
    builder, _, files = fixture
    adapter = ResourceAdapter(originals, builder.trust)
    for phase in ("before", "active", "after"):
        if phase == "active":
            adapter.activate(files[DDS])
            with pytest.raises(ValueError):
                adapter.verify_restored()
        if phase == "after":
            adapter.deactivate()
            adapter.verify_restored()
        for key, expected in [
            (WHITE, files[DDS] if phase == "active" else originals[0]),
            (BLUE, originals[1]),
        ]:
            assert adapter.read(key) == expected
            chunks = [adapter.level(key, i) for i in range(9)]
            assert all(chunk.readonly for chunk in chunks)
            assert b"".join(chunks) == expected[148:]
        for index in (-1, 9, 0.0, True):
            with pytest.raises(ValueError):
                adapter.level(WHITE, index)


@pytest.mark.parametrize("location", [4, 24, 76, 80, 112, 144])
def test_dds_header_agrees_with_cpp(location, originals):
    bad = bytearray(originals[0])
    bad[location] ^= 4 if location == 80 else 128
    with pytest.raises(ValueError):
        mip_blocks(bad)


def test_reject_reader_mixup(sim, fixture, originals):
    sim.reader = lambda path, folder: originals[::-1]
    with pytest.raises(ValueError, match="origem divergente"):
        sim.run(fixture[1])
    assert sim.status() == "failed" and not list(sim.root.iterdir())
    assert sim.adapter is None
    with pytest.raises(ValueError):
        sim.stage(fixture[1])


def test_audit_rejects_wrong_level_after_activation(sim, fixture, monkeypatch):
    activate = sim.activate

    def changed():
        activate()
        sim.audit["texture"]["mips"][8]["sha256"] = "f" * 64

    monkeypatch.setattr(sim, "activate", changed)
    with pytest.raises(ValueError, match="Níveis divergentes"):
        sim.run(fixture[1])
    assert sim.status() == "verified"
    assert sim.resolve(1019) == sim.expected.original_dds and not list(
        sim.root.iterdir()
    )


def test_reader_failure_replaces_success_without_logging_details(
    fixture, sim, monkeypatch
):
    def timeout(source, folder):
        (folder / "temporary.dds").write_bytes(b"temporary")
        raise HTTPException(408, "secret path")

    monkeypatch.setattr(runtime, "workspace", lambda: sim.root)
    monkeypatch.setattr(runtime, "context", lambda: CTX)
    monkeypatch.setattr(runtime, "local_source", lambda: sim.source)
    monkeypatch.setattr(runtime, "TEST_001", fixture[0].trust)
    monkeypatch.setattr(runtime, "read_originals", timeout)
    (sim.root / "MM-TEST-001-v1.zip").write_bytes(fixture[1])
    log = sim.root / "runtime-last.json"
    log.write_bytes(b'{"result":"previous success"}')
    with TestClient(app) as client:
        response = client.post("/api/runtime/simulate", json={})
        assert response.status_code == 408
        assert "secret" not in response.text
    assert "secret" not in log.read_text()
    assert json.loads(log.read_bytes())["result"] == "failed"
    assert not list(sim.root.glob("mm-sim-*"))


def test_diagnostic_omits_local_data_and_has_no_console_operation(sim, monkeypatch):
    monkeypatch.setattr(runtime, "workspace", lambda: sim.root)
    monkeypatch.setattr(
        runtime, "context", lambda: replace(CTX, shadowmount="private-string")
    )
    monkeypatch.setattr(runtime, "local_source", lambda: sim.source)
    monkeypatch.setattr(runtime, "cli", lambda: None)
    with TestClient(app) as client:
        response = client.get("/api/runtime/diagnostic.json")
        assert response.status_code == 200
        assert response.headers["content-disposition"].startswith("attachment;")
        assert "private-string" not in response.text
        data = response.json()
        assert not data["simulation_ready"] and data["console_actions_available"]
        assert not data["console_validated"] and not data["pack_sha256"]
        assert data["requested"]["entry"] == 1019 and data["preserve"]["entry"] == 674
        assert all(
            not p["supported"] for p in data["providers"] if p["id"] != "simulator"
        )
        assert all(p["checks"] for p in data["providers"])
        assert client.get("/api/runtime/diagnostic.json").content == response.content
    assert not list(sim.root.iterdir())
