import json

import pytest
from fastapi import HTTPException

from backend.rage import local_restore
from backend.settings import sha
from scripts.rehearse_restore import BLOCK, rehearse


def test_partial_final_block_and_receipt(tmp_path):
    original = tmp_path / "original"
    test = tmp_path / "test"
    original.write_bytes(bytes(BLOCK * 2 + 5))
    test.write_bytes(b"a" + bytes(BLOCK * 2 + 3) + b"b")
    hashes = sha(original), sha(test)
    result = rehearse(original, test, tmp_path, *hashes)
    assert result["changedBlocks"] == 2 and result["backupBytes"] == BLOCK + 5
    assert hashes == (sha(original), sha(test))
    assert len(list(tmp_path.iterdir())) == 2
    report = tmp_path / "validation.json"
    receipt = tmp_path / "restore-check.json"
    receipt.write_text(json.dumps(result))
    info = {**result, "originalBytes": result["bytes"], "copyBytes": result["bytes"]}
    assert local_restore(report, info)["blocks"] == 2
    info["copySHA256"] = "mismatch"
    assert local_restore(report, info) is None
    receipt.write_text("{")
    assert local_restore(report, info) is None


def test_reject_modified_copy(tmp_path):
    original = tmp_path / "original"
    test = tmp_path / "test"
    original.write_bytes(b"abc")
    test.write_bytes(b"123")
    with pytest.raises(HTTPException, match="Cópia divergente"):
        rehearse(original, test, tmp_path, sha(original), "stale")
    assert len(list(tmp_path.iterdir())) == 2
