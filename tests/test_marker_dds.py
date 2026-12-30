"""Testes do DDS sintético de marcadores R/G/B + read-back."""

import io
import zipfile

import pytest
from PIL import Image

from backend import marker_dds as md
from backend.mask_flags import MARKER_PATCHES


def decode_block(block):
    image = Image.frombytes("RGBA", (4, 4), block, "bcn", 7, "BC7")
    return {image.getpixel((x, y)) for y in range(4) for x in range(4)}


@pytest.mark.parametrize("rgba", [(255, 0, 0, 255), (0, 255, 0, 255),
                                  (0, 0, 255, 255), (128, 128, 128, 255),
                                  (255, 255, 255, 255), (0, 0, 0, 255)])
def test_constant_block_decodes_uniform_within_one(rgba):
    pixels = decode_block(md.constant_bc7_block(rgba))
    assert len(pixels) == 1
    (got,) = pixels
    assert max(abs(got[i] - rgba[i]) for i in range(4)) <= 1


def test_constant_block_rejects_bad_color():
    with pytest.raises(md.MarkerDdsError):
        md.constant_bc7_block((256, 0, 0, 255))


def test_marker_dds_shape_and_determinism():
    dds = md.build_marker_dds()
    assert len(dds) == 1_398_244  # mesmo tamanho do DDS do Pack v2
    assert dds == md.build_marker_dds()
    assert sorted(md.split_mips(dds)) == sorted(md.SIZES)


def test_readback_patch_centers_all_checked_mips():
    audit = md.read_back(md.build_marker_dds())
    assert audit["readback_ok"] is True
    assert audit["max_error_checked"] <= 1
    assert audit["slot"] == 4 and audit["control_entry_untouched"] == 674
    assert audit["evidence"] == "D" and audit["native_ready"] is False
    checked = [level for level in audit["levels"] if level["checked"]]
    assert [level["size"] for level in checked] == [1024, 512, 256, 128, 64]
    for level in checked:
        assert [s["patch"] for s in level["samples"]] == [
            name for name, _ in MARKER_PATCHES]
        assert all(s["got"][3] >= 254 for s in level["samples"])


def test_readback_rejects_tampered_dds():
    dds = bytearray(md.build_marker_dds())
    dds[10] ^= 0xFF
    with pytest.raises(md.MarkerDdsError):
        md.read_back(bytes(dds))
    with pytest.raises(md.MarkerDdsError):
        md.read_back(md.build_marker_dds()[:-16])


def test_marker_pack_deterministic_and_validates():
    pack = md.build_marker_pack()
    assert pack == md.build_marker_pack()
    result = md.validate_marker_pack(pack)
    assert result["valid"] is True
    assert result["manifest"]["synthetic"] is True
    assert result["manifest"]["native_ready"] is False
    with zipfile.ZipFile(io.BytesIO(pack)) as z:
        assert set(z.namelist()) == {md.PREFIX + n for n in md.FILES}


def test_marker_pack_rejects_tampering():
    pack = bytearray(md.build_marker_pack())
    pack[bytes(pack).index(b"DDS ") + 1000] ^= 0xFF
    with pytest.raises(md.MarkerDdsError):
        md.validate_marker_pack(bytes(pack))
    with pytest.raises(md.MarkerDdsError):
        md.validate_marker_pack(b"not a zip")
