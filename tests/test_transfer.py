import ftplib
import hashlib
import sqlite3
from unittest.mock import Mock

import pytest
from fastapi import HTTPException

from backend import catalog, rage
from scripts import copy_assets


class FakeFTP:
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def retrbinary(self, cmd, writer, blocksize, rest):
        assert cmd == "RETR " + copy_assets.BASE + copy_assets.FILES[0]
        if rest and self.fail_rest:
            raise ftplib.error_perm("unsupported")
        writer(b"abcdef"[rest or 0 :])


@pytest.mark.parametrize("fail_rest", [False, True])
def test_resume(tmp_path, monkeypatch, fail_rest):
    ftp = FakeFTP()
    ftp.fail_rest = fail_rest
    monkeypatch.setattr(copy_assets, "remote", lambda _: ftp)
    file = tmp_path / "test.ttpf"
    (tmp_path / "test.ttpf.part").write_bytes(b"abc")
    assert (
        copy_assets.copy("local", copy_assets.FILES[0], 6, file)
        == hashlib.sha256(b"abcdef").hexdigest()
    )
    assert file.read_bytes() == b"abcdef"


def test_ttp_index(tmp_path, monkeypatch):
    assert catalog.classify(".ttpf") == "textura"
    p = tmp_path / "fixture.ttpf"
    p.touch()
    (tmp_path / "gta6_names").mkdir()
    (tmp_path / "gta6_names/vocabulary.txt").touch()
    content = "fixture: 1 texture(s) for PlayStation 5 in 0 rows; complete\n 0 hash_0000000000000000   256x256 Bc1Unorm (0x239)   yes, 7 mip(s)\n"
    mock = Mock(
        side_effect=[content, content.replace("hash_0000000000000000", "fixture")]
    )
    monkeypatch.setattr(rage, "cli", lambda: tmp_path / "cli")
    monkeypatch.setattr(rage, "run", mock)
    db = sqlite3.connect(":memory:")
    req = rage.Request(origin=p.name, action="info", q="fixture")
    result = rage.inspect_pack(db, p, req)
    assert result["total"] == 1
    assert result["items"][0]["hash"] == "hash_0000000000000000"
    req.q = "512x512"
    assert rage.inspect_pack(db, p, req)["total"] == 0
    assert mock.call_count == 2
    with pytest.raises(HTTPException):
        rage.ttp_rows(content.replace("1 texture", "3 texture"))
    with pytest.raises(HTTPException):
        rage.ttp_rows("unsupported")
