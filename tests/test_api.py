import base64
import io
import json
import sqlite3
from unittest.mock import Mock

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from PIL import Image

from backend import main, rage
from backend import settings as st


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(st, "CONFIG", tmp_path / "settings.json")
    st.save(st.Config(workspace=str(tmp_path / "workspace")))
    with TestClient(main.app) as c:
        yield c


def test_config(client, tmp_path):
    cfg = client.get("/api/config").json()
    for change in [
        {"source": str(tmp_path)},
        {"version": "?"},
        {"source": str(tmp_path / "missing")},
        {"workspace": "../workspace"},
        {"ip": "8.8.8.8"},
    ]:
        assert client.put("/api/config", json=cfg | change).status_code == 400
    assert client.post("/api/ftp", json={}).status_code == 400
    assert (
        client.put(
            "/api/config", json=cfg, headers={"origin": "https://example.org"}
        ).status_code
        == 403
    )
    assert client.get("/api/health", headers={"host": "evil.local"}).status_code == 400


def test_backup(client):
    assert client.put("/api/project", json={"a": 1}).is_success
    name = client.post("/api/backup", json={}).json()
    client.put("/api/project", json={"a": 2})
    assert client.post("/api/restore/" + name, json={}).is_success
    assert client.get("/api/project").json() == {"a": 1}
    (st.workspace() / (name + ".json")).write_text("{}")
    assert client.post("/api/restore/" + name, json={}).status_code == 400


def png(color):
    b = io.BytesIO()
    Image.new("RGBA", (16, 16), color).save(b, "PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


def test_export(client):
    data = {
        "original": png((0, 0, 0, 70)),
        "modified": png((255, 1, 1, 70)),
        "area": {"x": 0, "y": 0, "w": 16, "h": 16},
    }
    r = client.post("/api/export", json=data).json()
    assert r["alphaChanged"] is False
    i = r["id"]
    assert (
        client.post("/api/simulate/" + i, json={}).json()["files"]["stamp.zip"]
        == r["package"]
    )
    from scripts.check_package import check

    assert check(st.workspace() / i)
    (st.workspace() / i / "modified.png").write_bytes(b"?")
    assert client.get("/api/png/" + i).status_code == 400
    data["area"]["w"] = 12
    assert client.post("/api/export", json=data).status_code == 400
    assert client.post("/api/export", json={}).status_code == 400


def test_listing(client, tmp_path, monkeypatch):
    mock = Mock(
        return_value=json.dumps(
            [
                {
                    "index": 1,
                    "name": None,
                    "hash": "0x0000000000000000",
                    "kind": "resource",
                    "real": 12,
                    "stored": 12,
                    "cipher": True,
                }
            ]
        )
    )
    monkeypatch.setattr(rage, "run", mock)
    monkeypatch.setattr(rage, "cli", lambda: tmp_path / "cli")
    p = tmp_path / "test.rpf"
    p.write_bytes(b"fixture")
    db = sqlite3.connect(":memory:")
    r = rage.Request(origin=p.name, q="resource")
    assert rage.listing(db, p, r)["total"] == 1
    assert rage.listing(db, p, r)["items"][0]["index"] == 1
    assert mock.call_count == 1
    r.action = "wardrobe"
    mock.return_value = "header\nresource\nkit"
    assert "Correspondências: 1" in rage.listing(db, p, r)["message"]
    assert mock.call_args.args[:3] == ("rpf9", "catalogue", "peds")
    r.action = "extract"
    with pytest.raises(HTTPException):
        rage.listing(db, p, r)


def test_space(client, monkeypatch):
    monkeypatch.setattr(st.shutil, "disk_usage", lambda p: Mock(free=1))
    with pytest.raises(HTTPException):
        st.space(st.workspace())


def test_cli(client, tmp_path):
    c = st.config()
    c.cli = str(tmp_path / "absent")
    st.save(c)
    with pytest.raises(HTTPException):
        rage.cli()
    assert main.diagnostics()["cli"] == "Indisponível"


def test_real_help(client):
    if not st.CLI.exists():
        pytest.skip("Sem CLI instalada")
    assert "0.2.0" in rage.run("--version")
    p = st.workspace() / "invalid.rpf"
    p.write_bytes(b"RPF?")
    with pytest.raises(HTTPException):
        rage.run("rpf9", "list", p, "--json")
