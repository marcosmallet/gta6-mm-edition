import io
import json
import struct
import zipfile

import pytest
from PIL import Image

from backend.rage import checked_audit
from scripts.audit_shirt import compare, levels
from scripts.probe_color import BOX, HASH, compose
from scripts.shirt_bundle import make_bundle


def test_dds_sizes_and_truncation():
    dds = bytearray(1398244)
    dds[:4] = b"DDS "
    struct.pack_into("<I", dds, 4, 124)
    struct.pack_into("<II4s", dds, 76, 32, 4, b"DX10")
    struct.pack_into("<5I", dds, 12, 1024, 1024, 0, 0, 9)
    struct.pack_into("<4I", dds, 128, 99, 3, 0, 1)
    assert list(levels(dds)) == [str(1024 >> i) for i in range(9)]
    with pytest.raises(ValueError):
        levels(dds[:-1])
    dds[128] = 98
    with pytest.raises(ValueError):
        levels(dds)


def test_only_white_and_all_levels():
    initial = {f"{i}.dds": "a" for i in range(1716)}
    altered = {**initial, "1019.dds": "b"}
    mips = {str(1024 >> i): "1" for i in range(9)}
    new = dict.fromkeys(mips, "2")
    result = compare((initial, mips), (altered, new))
    info = {
        "passed": True,
        "entry": 1019,
        "total": 1716,
        "hash": "hash_" + HASH,
        "originalSHA256": "one",
        "copySHA256": "two",
    }
    assert not checked_audit(info, result)
    result.update(originalSHA256="one", copySHA256="two")
    assert checked_audit(info, result)
    with pytest.raises(ValueError):
        compare((initial, mips), (altered, mips))
    altered["674.dds"] = "c"
    with pytest.raises(ValueError):
        compare((initial, mips), (altered, new))


def test_clean_stamp():
    base = Image.new("RGBA", (1024, 1024), (22, 11, 44, 0))
    base.paste("red", BOX)
    art, _ = compose(base)
    with zipfile.ZipFile(io.BytesIO(make_bundle(base, art))) as z:
        assert set(z.namelist()) == {"stamp.png", "manifest.json"}
        assert not json.loads(z.read("manifest.json"))["consoleValidated"]
        with Image.open(io.BytesIO(z.read("stamp.png"))) as im:
            assert im.size == (688, 992)
            assert im.getpixel((0, 0)) == (0, 0, 0, 0)
    art.putpixel((0, 0), (1, 1, 1, 0))
    with pytest.raises(ValueError):
        make_bundle(base, art)
