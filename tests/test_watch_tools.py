import base64

import httpx
import pytest
from fastapi.testclient import TestClient

from backend import runtime
from backend.main import app
from scripts.watch_tools import CATALOG, collect, markdown, summarize


def test_catalog_conditional_requests_and_deduplication():
    calls = []

    def handle(request):
        calls.append(request)
        assert request.url.host == "api.github.com"
        assert request.method == "GET" and not request.content
        assert "Authorization" not in request.headers
        if "if-none-match" in request.headers and not request.url.path.endswith(
            "/readme"
        ):
            return httpx.Response(304)
        if request.url.path.endswith("/readme"):
            content = b"https://github.com/demo/one"
            if len(calls) > 4:
                content += b" https://github.com/demo/two https://github.com/demo/two"
            value = {
                "sha": str(len(calls)),
                "content": base64.b64encode(content).decode(),
            }
        else:
            value = []
        return httpx.Response(200, headers={"etag": '"v1"'}, json=value)

    with httpx.Client(transport=httpx.MockTransport(handle)) as client:
        first = collect(client, [CATALOG, CATALOG], {}, "date1")
        assert len(calls) == 4
        after = collect(client, [CATALOG], first["sources"], "date2")
        assert len(after["changes"]) == 1 and not after["errors"]
        assert after["changes"][0]["new_projects"] == ["demo/two"]
        assert after["evidence_level"] == "F" and "demo/two" in markdown(after)
        with pytest.raises(ValueError):
            collect(client, ["//example.invalid/path"], {}, "date3")


def test_watch_stops_at_rate_limit():
    requests = []

    def handle(request):
        requests.append(request)
        return httpx.Response(429)

    with httpx.Client(transport=httpx.MockTransport(handle)) as client:
        report = collect(client, [CATALOG], {}, "date")
        assert len(requests) == 1 and len(report["errors"]) == 4
    item = {"title": "PS5 texture", "number": 4, "state": "open", "updated_at": "today"}
    assert summarize(
        "issues", [item, item | {"pull_request": {}}, item | {"title": "other"}]
    ) == [{"title": "PS5 texture", "number": 4, "state": "open", "updated": "today"}]


def test_single_issue_from_github_is_an_object():
    item = {"number": 239, "state": "open", "title": "SIGBUS", "updated_at": "date"}
    assert summarize("issues/239", item) == [
        {"number": 239, "state": "open", "title": "SIGBUS", "updated": "date"}
    ]


def test_watch_offline_download(tmp_path, monkeypatch):
    monkeypatch.setattr(runtime, "workspace", lambda: tmp_path)
    with TestClient(app) as client:
        assert client.get("/api/runtime/observations/json").status_code == 404
        (tmp_path / "mm-watch.json").write_text("{}")
        assert client.get("/api/runtime/observations/json").json() == {}
        assert client.get("/api/runtime/observations/zip").status_code == 422
