import json

import pytest
from PIL import Image, ImageColor

from backend import rage
from scripts import copy_assets
from scripts.probe_color import BOX, COLORS, HASH, compose
from scripts.probe_outline import verify


def test_color_composition():
    im = Image.new("RGBA", (1024, 1024), (1, 2, 3, 0))
    with pytest.raises(ValueError):
        compose(im)
    im.paste("white", BOX)
    out, box = compose(im)
    assert im.getpixel((168, 16)) == (255, 255, 255, 255)
    assert out.getbbox() == (205, 225, 819, 800)
    assert verify(im, out, out, box)["outsideRGBAbounds"] is None
    for i, color in enumerate(COLORS):
        assert out.getpixel((290 + 110 * i, 724)) == ImageColor.getcolor(color, "RGBA")


def test_unverified_color_hidden(tmp_path, monkeypatch):
    monkeypatch.setattr(copy_assets, "LOG", tmp_path)
    monkeypatch.setattr(rage, "source", lambda: copy_assets.ROOT.resolve())
    folder = tmp_path / "rgb-example"
    folder.mkdir()
    (folder / "preview.png").touch()
    report = folder / "validation.json"
    data = {
        "hash": "hash_" + HASH,
        "entry": 1019,
        "sourceUnchanged": True,
        "metadataUnchanged": True,
        "outsideRGBAbounds": None,
    }
    report.write_text(json.dumps(data))
    assert rage.verified_probe(True) == (None, None)
    report.write_text(json.dumps(dict(data, passed=True)))
    assert rage.verified_probe(True)[0] == report
    assert rage.verified_probe(False) == (None, None)
