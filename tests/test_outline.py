from PIL import Image, ImageDraw

from scripts.match_outline import signature
from scripts.probe_outline import verify
from scripts.scan_decals import measure


def test_mask_and_bounds(tmp_path):
    orig = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    assert measure(orig) is None
    test = orig.copy()
    draw = ImageDraw.Draw(test)
    for y in (24, 70):
        draw.rectangle((20, y, 109, y + 29), outline="green", width=5)
    quality, crop = measure(test)
    assert quality > 50 and crop.width == 90
    box = (20, 24, 110, 100)
    assert verify(orig, test, test, box)["outsideRGBAbounds"] is None
    bad = test.copy()
    bad.putpixel((0, 0), (0, 255, 0, 0))
    assert verify(orig, test, bad, box)["outsideRGBAbounds"] == (0, 0, 1, 1)
    f = tmp_path / "thumb.jpg"
    test.convert("RGB").save(f)
    assert signature(f).size == (80, 58)
