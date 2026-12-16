import base64
import io
import json
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, PngImagePlugin

from backend import dds_author as dds
from backend import production
from backend.mm_pack import BOX, SIZES, canonical, digest


def test_area_checks_rgb_even_if_alpha_is_zero():
    source = Image.new("RGBA", dds.CANVAS)
    edited = source.copy()
    edited.putpixel((0, 0), (255, 0, 0, 0))
    with pytest.raises(ValueError, match="fora da área"):
        dds.composition_bounds(source, edited, BOX)
    edited = source.copy()
    edited.putpixel((168, 16), (40, 60, 180, 120))
    assert dds.composition_bounds(source, edited, BOX) == (168, 16, 169, 17)


def test_box_filters_in_linear_space_without_transparent_color():
    src = Image.new("RGBA", dds.CANVAS, (255, 0, 0, 0))
    src.paste((0, 0, 255, 255), (0, 0, 1, 2))
    for mip in list(dds.mip_images(src, "box"))[1:2]:
        assert mip.getpixel((0, 0)) == (0, 0, 255, 128)
        assert mip.getpixel((1, 0)) == (0, 0, 0, 0)


def test_png_rejects_invalid_and_wrong_size():
    with pytest.raises(ValueError, match="Cabeçalho"):
        dds.read_png(b"not png")
    with pytest.raises(ValueError, match="Dimensões"):
        dds.read_png(dds.png_bytes(Image.new("RGBA", (4, 8))), dds.CANVAS)
    profile = PngImagePlugin.PngInfo()
    profile.add(b"gAMA", (100000).to_bytes(4, "big"))
    stream = io.BytesIO()
    Image.new("RGBA", (4, 4)).save(stream, "PNG", pnginfo=profile)
    with pytest.raises(ValueError, match="sRGB"):
        dds.read_png(stream.getvalue())


@pytest.fixture(scope="module")
def pixels():
    base = Image.new("RGBA", dds.CANVAS, (0, 0, 0, 0))
    art = Image.new("RGBA", (256, 256))
    draw = ImageDraw.Draw(art)
    draw.rectangle((0, 0, 255, 127), fill=(151, 36, 204, 127))
    draw.ellipse((15, 36, 239, 234), fill=(39, 240, 186, 230))
    composite = base.copy()
    composite.paste(art, (384, 368))
    return tuple(map(dds.png_bytes, (base, composite, art)))


@pytest.fixture(scope="module")
def artifact(pixels):
    pytest.importorskip("ispc_texcomp")
    return production.build(*pixels, BOX, dds.DEFAULT_FILTER)[0]


def test_dds_and_pack_round_trip(artifact):
    manifest, files = production.validate(artifact)
    assert manifest.changed_box == (384, 368, 640, 603)
    assert manifest.base_provenance == "local-unverified"
    raw = files["stamp.dds"]
    levels = dds.validate_dds(raw)
    assert (len(raw), list(levels)) == (1_398_244, SIZES)
    assert all(len(levels[dim]) == dim * dim for dim in SIZES)
    alpha = dds.decode_level(levels, 1024).getchannel("A")
    assert alpha.getpixel((0, 0)) == 0
    assert abs(alpha.getpixel((400, 375)) - 127) <= 3
    details = json.loads(files["quality.json"])
    assert details[0]["difference"]["max_rgba"][3] < 40
    assert all(
        abs(item["alpha_coverage_input"] - item["alpha_coverage_output"]) <= 0.04
        for item in details
    )
    assert max(item["difference"]["mae_rgba"][3] for item in details) < 5
    assert details[0]["sha256"] == digest(levels[1024])


@pytest.mark.parametrize(
    "offset,replacement", [(128, b"\x62"), (28, b"\x08"), (148, b"\x00")]
)
def test_dds_rejects_bad_format_and_blocks(artifact, offset, replacement):
    raw = production.validate(artifact)[1]["stamp.dds"]
    changed = raw[:offset] + replacement + raw[offset + len(replacement) :]
    assert raw != changed
    with pytest.raises(ValueError):
        dds.validate_dds(changed)
    with pytest.raises(ValueError):
        dds.validate_dds(raw[:-1])


def test_pack_rejects_corruption_paths_and_unjustified_quality(artifact):
    _, existing = production.validate(artifact)
    files = dict(existing)
    files["art.png"] = b"corrupt"
    with pytest.raises(ValueError, match="Hashes"):
        production.validate(production.zip_bytes(files))
    files["../art.png"] = files.pop("art.png")
    with pytest.raises(ValueError, match="caminho"):
        production.validate(production.zip_bytes(files))
    files = dict(existing)
    files["quality.json"] = b"[]"
    manifest = json.loads(files["manifest.json"])
    manifest["files"]["quality.json"] = digest(files["quality.json"])
    files["manifest.json"] = canonical(manifest)
    with pytest.raises(ValueError, match="Auditoria"):
        production.validate(production.zip_bytes(files))
    with pytest.raises(ValueError):
        production.validate(io.BytesIO(b"truncated").getvalue())
    with pytest.raises(ValueError, match="canônica"):
        production.validate(artifact + b"extra")
    edited = dict(existing)
    manifest = json.loads(edited["manifest.json"])
    manifest.pop("schema_version")
    edited["manifest.json"] = canonical(manifest)
    with pytest.raises(ValueError, match="Manifesto incompleto"):
        production.validate(production.zip_bytes(edited))
    manifest["schema_version"] = 2
    manifest["base_provenance"] = "authenticated-1019"
    edited["manifest.json"] = canonical(manifest)
    with pytest.raises(ValueError, match="procedência"):
        production.validate(production.zip_bytes(edited))


def test_structurally_valid_dds_with_lost_alpha_is_rejected(artifact):
    codec = dds.encoder()
    settings = codec.BC7EncSettings.from_profile(dds.PROFILE)
    p = Image.new("RGBA", (4, 4), (200, 20, 120, 255))
    block = codec.compress_blocks_bc7(
        codec.RGBASurface(p.tobytes(), 4, 4, 16), settings
    )
    opaque = dds.dds_header() + b"".join(block * (n * n // 16) for n in SIZES)
    assert len(dds.validate_dds(opaque)) == 9
    composition = production.validate(artifact)[1]["composition.png"]
    with pytest.raises(ValueError, match="perdeu a transparência"):
        dds.audit(opaque, dds.mip_images(dds.read_png(composition), dds.DEFAULT_FILTER))


def test_independent_cli_reproduces_package(tmp_path, artifact):
    path = tmp_path / "production.zip"
    path.write_bytes(artifact)
    outcome = subprocess.run(
        [sys.executable, "-m", "backend.production", str(path), "--reproduce"],
        capture_output=True,
        check=True,
        timeout=45,
    )
    report = json.loads(outcome.stdout)
    assert report["reproduced"] and report["sha256"] == digest(artifact)


def test_round_trip_in_workflow_without_touching_source(
    tmp_path, monkeypatch, pixels, artifact
):
    from backend.main import app

    monkeypatch.setattr(production, "workspace", lambda: tmp_path)
    c = TestClient(app)
    body = {
        name: "data:image/png;base64," + base64.b64encode(p).decode()
        for name, p in zip(("original", "modified", "art"), pixels, strict=True)
    }
    body.update(
        area=list(BOX), artwork="synthetic-fixture", mip_filter=dds.DEFAULT_FILTER
    )
    r = c.post("/api/production", json=body)
    assert r.status_code == 200, r.text
    key = r.json()["id"]
    assert key == digest(artifact)
    root = f"/api/production/{key}"
    assert c.get(root + "/zip").content == artifact
    assert c.get(root + "/dds").content == production.validate(artifact)[1]["stamp.dds"]
    assert dds.read_png(c.get(root + "/mip/8").content).size == (4, 4)
    assert c.get(root + "/mip/9").status_code == 404
    assert (
        c.post("/api/production", json={**body, "area": [0, 0, 1024, 1024]}).status_code
        == 422
    )
    path = tmp_path / "production" / (key + ".zip")
    path.write_bytes(artifact[:-1])
    assert c.get(root + "/dds").status_code == 400


def test_unavailable_encoder_is_visible_and_busy_is_bounded(monkeypatch):
    from backend.main import app

    def unavailable():
        raise RuntimeError("encoder indisponível")

    monkeypatch.setattr(dds, "encoder", unavailable)
    c = TestClient(app)
    assert c.get("/api/production/capability").json()["available"] is False
    with production.BUSY:
        assert (
            c.post(
                "/api/production",
                json={
                    "original": "",
                    "modified": "",
                    "art": "",
                    "area": list(BOX),
                    "artwork": "editor-layer",
                },
            ).status_code
            == 409
        )
