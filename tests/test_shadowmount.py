import json
from unittest.mock import Mock

import pytest
from fastapi import HTTPException

from backend import settings, shadowmount


def test_version_change_invalidates_confirmation(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "CONFIG", tmp_path / "settings.json")
    cfg = settings.Config(
        workspace=str(tmp_path / "workspace"), version="01.002.001", approved=True
    )
    settings.save(cfg)
    cfg.version = "1.002.002"
    settings.save(cfg)
    assert settings.config().version == "01.002.002"
    assert not settings.config().approved


def test_only_metadata(monkeypatch):
    connection = Mock()
    monkeypatch.setattr(shadowmount.http.client, "HTTPConnection", connection)
    response = connection.return_value.getresponse.return_value
    response.status = 200
    response.read.side_effect = [
        json.dumps({"status": 0, "api_version": 1, "shadowmount_version": "1.7beta12"}),
        json.dumps(
            {
                "status": 0,
                "title_id": "PPSA38500",
                "platform": "ps5",
                "version": "01.002.002",
                "source_type": "pkg",
                "installed_pkg": True,
                "backport_path": "",
                "path": "private",
            }
        ),
    ]
    with pytest.raises(HTTPException):
        shadowmount.inspect_game("127.0.0.1")
    connection.assert_not_called()
    info = shadowmount.inspect_game("192.168.1.50")
    assert "private" not in str(info)
    assert info["installed_pkg"] and info["hasBackport"] is False
    assert [
        (c.args[1], json.loads(c.args[2]))
        for c in connection.return_value.request.call_args_list
    ] == [("/api/v1/version", {}), ("/api/v1/games/info", {"title_id": "PPSA38500"})]
