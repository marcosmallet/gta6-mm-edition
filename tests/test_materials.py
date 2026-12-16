import struct
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend import material_audit as audit
from backend import materials as m


def test_etpf_metadata_is_read_only(tmp_path):
    source = tmp_path / "synthetic.ttpf"
    header = struct.pack("<4sIII", b"ETPF", 0x270, 1, 0)
    fixture = header + struct.pack(
        "<IIQQ", 15 | (31 << 14) | (4 << 28), (99 << 3) | 1, 0, 123
    )
    source.write_bytes(fixture)
    assert audit.etpf(source, 0) == ("000000000000007B", 16, 32, 5, 99)
    with pytest.raises(ValueError):
        audit.etpf(source, 1)
    assert source.read_bytes() == fixture
    assert all(audit.joaat(item.garment) == item.item_hash for item in m.reference())


def test_transform_audit_rejects_wrong_uv(tmp_path):
    xml = tmp_path / "fixture.xml"
    item = next(m.reference())
    template = f"""<root><records><Item><Name>hash_{item.material["RecordName"]}</Name>
        <Uv value="1"/><UvTransform>{m.TRANSFORM}</UvTransform><DrawableName value="0"/>
        <hash_EF888D7E><Item><hash_5ADAFF50><Item value="{int(item.texture_hash, 16)}"/>
        </hash_5ADAFF50></Item></hash_EF888D7E>
        <LayerItems><Item><Name>hash_A2A1EB20</Name></Item></LayerItems>
        </Item></records></root>"""
    xml.write_text(template)
    assert audit.transforms(xml, {m.WHITE: item}) == {item.texture_hash: ["780E8D12"]}
    xml.write_text(template.replace('Uv value="1"', 'Uv value="2"'))
    with pytest.raises(ValueError, match="Uv"):
        audit.transforms(xml, {m.WHITE: item})


@pytest.fixture()
def api(tmp_path, monkeypatch):
    monkeypatch.setattr(m, "workspace", lambda: tmp_path)
    monkeypatch.setattr(m, "config", lambda: SimpleNamespace(source=""))
    app = FastAPI()
    app.include_router(m.router)
    with TestClient(app, base_url="http://testserver/") as client:
        yield client


def test_wardrobe_metadata_and_search(api):
    items = api.get("/api/materials").json()["items"]
    white, navy, vice = items
    assert [r["entry"] for r in items] == [1019, 674, 912]
    assert [len(r["references"]) for r in items] == [1, 1, 8]
    assert [r["material"]["MaskFlags"] for r in items] == ["0xF2", "0xC0", "0x72"]
    assert all(
        r["thumbnail"] is None and r["material"]["shader"] is None for r in items
    )
    assert white["material"]["UvTransform"] == navy["material"]["UvTransform"]
    assert vice["material"]["UvTransform"] is None
    assert white["material"]["RecordName"] != navy["material"]["RecordName"]
    for query in ("4215264c", "012_060", white["texture_hash"]):
        assert api.get("/api/materials", params={"q": query}).json()["items"] == [white]


def test_graph_has_provenance_and_gaps(api):
    data = api.get("/api/materials/graph?texture=8f380686fbccdd56").json()
    assert set(data["references"]) == {m.VICE, *m.SHARED}
    edges = data["edges"]
    assert len({e["id"] for e in edges}) == len(edges)
    assert all(
        e["date"] and e["source"] and e["platform"] == "PS5" and e["version"]
        for e in edges
    )
    assert len([e for e in edges if e["type"] == "mipmap"]) == 9
    assert any(
        e["type"] == "modelo" and e["to"] is None and e["confidence"] == "desconhecido"
        for e in edges
    )
    assert {e["evidence"] for e in edges} == {"E", "F", "D"}
    shared = api.get("/api/materials/graph?texture=" + m.LAYERS[0]).json()
    assert set(shared["references"]) == {m.WHITE, m.VICE}
    assert api.get("/api/materials/graph?texture=invalid").status_code == 422


def test_graph_import_and_notes_persist(api):
    texture = "9AD9A9CD2697B2E7"
    item = {
        "name": "Teste",
        "texture_hash": texture,
        "item_hash": "abcdef12",
        "material": {"name": "Malha", "shader": "PBR"},
    }
    assert api.post(
        "/api/materials/import", json={"source": "Fixture", "items": [item]}
    ).is_success
    data = api.get("/api/materials/graph?texture=" + texture).json()
    assert data["references"] == [m.WHITE, "ABCDEF12"]
    assert any(
        e["from"] == "material:Malha"
        and e["to"] == "texture:" + texture
        and e["evidence"] == "F"
        for e in data["edges"]
    )
    for kind in ["hypothesis", "experiment"]:
        assert api.post(
            "/api/materials/notes",
            json={"kind": kind, "item_hash": "abcdef12", "text": "Sem evidência"},
        ).is_success
    entry = api.get("/api/materials?q=Teste").json()["items"][0]
    assert [n["kind"] for n in entry["notes"]] == ["experiment", "hypothesis"]
    assert entry["confidence"] == "não verificado"
    assert entry["entry"] is None


def test_rejects_conflicts_and_rollback(api):
    item = {
        "name": "Teste",
        "texture_hash": "0011223344556677",
        "item_hash": "DEADBEEF",
    }
    items = [item, item | {"item_hash": m.NAVY}]
    assert (
        api.post(
            "/api/materials/import", json={"source": "Fixture", "items": items}
        ).status_code
        == 409
    )
    assert len(api.get("/api/materials").json()["items"]) == 3
    for invalid in [
        {"file": "../base.png"},
        {"entry": -1},
        {"confidence": "A"},
        {"mips": 17},
        {"name": " "},
    ]:
        assert (
            api.post(
                "/api/materials/import",
                json={"source": "Teste", "items": [item | invalid]},
            ).status_code
            == 422
        )
    assert (
        api.post(
            "/api/materials/notes",
            json={"item_hash": "DEADBEEF", "kind": "experiment", "text": "x"},
        ).status_code
        == 400
    )
    assert (
        api.post(
            "/api/materials/notes",
            json={"item_hash": m.WHITE, "kind": "experiment", "text": " "},
        ).status_code
        == 422
    )
