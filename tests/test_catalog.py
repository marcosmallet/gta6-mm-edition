import hashlib
import io
import time
import zipfile
from contextlib import closing

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from PIL import Image

from backend import catalog as c


@pytest.fixture()
def api(tmp_path, monkeypatch):
    src, base = tmp_path / "drive", tmp_path / "work"
    src.mkdir()
    base.mkdir()
    monkeypatch.setattr(c, "source", lambda: src)
    monkeypatch.setattr(c, "workspace", lambda: base)
    monkeypatch.setattr(c, "state", dict(c.state))
    c.cancel.clear()
    app = FastAPI()
    app.include_router(c.router)
    with TestClient(app, base_url="http://testserver/api/catalog/") as client:
        yield client
    c.cancel.clear()


def scan():
    c.scan()
    for _ in range(400):
        if not c.state["running"]:
            return c.status()
        time.sleep(0.01)
    pytest.fail("Tempo esgotado")


def test_index(api):
    src = c.source()
    (src / "nested").mkdir()
    large = src / "large.rpf"
    with large.open("wb") as out:
        out.truncate(c.MAX_BYTES + 1)
    f = src / "nested" / "Vice_City.png"
    Image.new("RGBA", (400, 40), (250, 0, 0, 128)).save(f)
    original = f.read_bytes()
    digest = hashlib.sha256(original).hexdigest()
    assert scan()["changed"] == 2
    assert scan()["changed"] == 0
    assert c.search(kind="arquivo")["items"][0]["hash"] is None
    row = api.get(
        "search",
        params={
            "q": "VICE",
            "origin": "nested",
            "hash": digest[:12],
            "resolution": "400x40",
            "platform": "PS5",
        },
    ).json()["items"][0]
    assert row["hash"] == digest
    n = row["id"]
    assert api.post(f"favorite/{n}").json()["favorite"]
    assert c.search(favorite=True)["total"] == 1
    assert api.post(f"confirm/{n}").json()["confirmed"] == n
    assert c.status()["confirmed"] == n
    thumb = api.get(f"thumb/{n}").content
    assert Image.open(io.BytesIO(thumb)).width == 256
    assert api.get(f"thumb/{n}").content == thumb
    assert api.delete("cache").is_success
    assert (
        Image.open(io.BytesIO(api.get(f"image/{n}?channel=A").content)).getpixel((0, 0))
        == 128
    )
    with zipfile.ZipFile(io.BytesIO(api.post("export", json=[n]).content)) as z:
        assert Image.open(io.BytesIO(z.read(z.namelist()[0]))).getpixel((0, 0)) == (
            250,
            0,
            0,
            128,
        )
    assert f.read_bytes() == original
    f.write_bytes(b"bad")
    assert api.get(f"image/{n}").status_code == 409
    assert scan()["errors"] == 1
    assert c.status()["confirmed"] is None
    assert api.get(f"image/{n}").status_code == 415
    f.unlink()
    assert scan()["total"] == 1
    assert api.get(f"image/{n}").status_code == 404


def test_rank(api):
    src = c.source()
    ref = Image.new("RGB", (128, 128), "white")
    ref.paste("red", (64, 64, 128, 128))
    ref.save(src / "z.png")
    Image.new("RGB", (64, 64), "blue").save(src / "a.jpg")
    scan()
    assert api.post("reference", files={"file": ("ref.png", b"bad")}).status_code == 400
    assert api.post("reference", files={"file": ("ref.png", c.encode(ref))}).is_success
    assert c.status()["reference"]
    assert c.search(rank=True)["items"][0]["name"] == "z.png"
    assert api.delete("reference").is_success
    assert not c.status()["reference"]
    assert c.relevance("vice_city", None, None) > c.relevance("jason", None, None)


def test_cancel(api):
    src = c.source()
    for i in range(30):
        (src / f"{i}.ptd").write_bytes(b"test")
    c.stop()
    c.run_scan(c.workspace(), src)
    assert c.state["cancelled"]
    assert scan()["total"] == 30
    assert len(c.search(page=2)["items"]) == 6
    assert api.post("export", json=[]).status_code == 400
    assert api.post("export", json=[1] * 25).status_code == 400
    assert api.post("export", json=[1]).status_code == 415


def test_outside(api):
    src = c.source()
    danger = src.parent / "private.png"
    Image.new("RGB", (32, 32), "white").save(danger)
    (src / "safe.png").write_bytes(danger.read_bytes())
    scan()
    with closing(c.db_open(c.workspace())) as db, db:
        db.execute("UPDATE assets SET origin=?", (str(danger),))
    assert api.get("image/1").status_code == 403
    src.rename(src.parent / "gone")
    with pytest.raises(HTTPException):
        c.scan()


def test_unconfigured(api, monkeypatch):
    def absent():
        raise HTTPException(400, "Indisponível")

    monkeypatch.setattr(c, "workspace", absent)
    assert api.get("status").json()["total"] == 0
    monkeypatch.setattr(c, "source", absent)
    assert "Configure a origem" in api.get("status").json()["message"]
    assert api.post("scan").status_code == 400


def test_storage(api, monkeypatch):
    def low_space(base):
        raise HTTPException(400, "Espaço insuficiente")

    monkeypatch.setattr(c, "space", low_space)
    assert api.post("scan").status_code == 400
    assert not c.state["running"]


def test_dds_preview(api):
    src = c.source()
    Image.new("RGBA", (16, 16), "red").save(src / "example.dds")
    assert scan()["images"] == 1
    row = c.search()["items"][0]
    assert row["format"] == "DDS"
    assert row["mipmaps"] == 1
    assert api.get("image/1?channel=R").is_success
    assert api.get("image/1?channel=other").status_code == 400
