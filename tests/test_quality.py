import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from test_runtime import synthetic_dds

from backend import quality
from backend.main import app
from backend.mm_pack import DDS, SIZES
from scripts.material_channels import channels


def test_visible_channels():
    image = Image.new("RGBA", (3, 1))
    image.putpixel((0, 0), (0, 255, 0, 0))
    assert channels(image)["mean_rgba"] is None
    image.putpixel((1, 0), (0, 200, 0, 1))
    image.putpixel((2, 0), (20, 20, 20, 255))
    result = channels(image)
    assert result["visible"] == 2 and result["different_rgb"] == 1
    assert result["mean_rgba"] == [10, 110, 10, 128]


def test_bc7_coverage_and_reference():
    data = synthetic_dds()
    no_reference = quality.analyze(data, None)
    assert "difference" not in no_reference["levels"][0]
    assert [v["size"] for v in no_reference["levels"]] == SIZES
    assert 0 < no_reference["levels"][0]["coverage_128"] < 1
    with Image.open(io.BytesIO(data)) as image:
        png = io.BytesIO()
        image.save(png, "PNG")
        base = quality.analyze(data, png.getvalue())["levels"][0]
        assert base["difference"]["max_rgba"] == [0] * 4
        assert not base["outside_changed"]
        image.putpixel((0, 0), (255, 0, 0, 0))
        modified = io.BytesIO()
        image.save(modified, "PNG")
    result = quality.analyze(data, modified.getvalue())["levels"][0]
    assert result["outside_changed"]
    assert result["difference"]["mae_premult_rgb"] == [0] * 3
    assert result["difference"]["psnr_rgb_db"] > 0


def test_quality_api(monkeypatch):
    data = synthetic_dds()
    monkeypatch.setattr(quality, "workspace", lambda: None)
    monkeypatch.setattr(quality, "validated", lambda _: (b"pack", None, {DDS: data}))
    monkeypatch.setattr(quality, "reference_png", lambda: None)
    with TestClient(app) as client:
        assert client.get("/api/quality").json()["reference"] == "Mip 0"
        assert client.get("/api/quality/mip/9").status_code == 404
        assert client.get("/api/quality/mip/-1").status_code == 404
        assert client.get("/api/quality/pack").content == b"pack"
        with Image.open(io.BytesIO(client.get("/api/quality/mip/8").content)) as im:
            assert im.size == (4, 4)


def test_quality_invalid():
    with pytest.raises(ValueError):
        quality.analyze(synthetic_dds()[:-1], None)
    with pytest.raises(ValueError):
        quality.difference(Image.new("RGB", (1, 1)), Image.new("RGBA", (1, 1)))


def test_linear_downsample_and_background_ssim():
    pair = Image.new("RGBA", (2, 1), "black")
    pair.putpixel((1, 0), (255, 255, 255, 255))
    linear = quality.linear_planes(pair)
    assert (
        quality.linear_error(linear, Image.new("RGBA", (1, 1), (188, 188, 188, 255)))[0]
        < 0.004
    )
    assert (
        quality.linear_error(linear, Image.new("RGBA", (1, 1), (128, 128, 128, 255)))[0]
        > 0.27
    )
    transparent = Image.new("RGBA", (2, 1), (200, 1, 1, 0))
    black = Image.new("RGBA", (2, 1), "black")
    diff = quality.difference(transparent, black)
    assert diff["ssim_global_black"] == 1 and diff["ssim_global_white"] < 0.001
    assert quality.grayscale_ssim(pair, pair, 255) == 1
