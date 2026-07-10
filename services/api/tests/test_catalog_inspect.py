import json
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient


class FakeResponse:
    def __init__(
        self,
        *,
        status_code: int = 200,
        content: bytes = b"{}",
        content_type: str = "application/json",
        chunk_size: int = 1024,
    ) -> None:
        self.status_code = status_code
        self._content = content
        self.headers = {"content-type": content_type}
        self._chunk_size = chunk_size

    def iter_bytes(self):
        data = self._content
        for index in range(0, len(data), self._chunk_size):
            yield data[index : index + self._chunk_size]
        if not data:
            return

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class FakeClient:
    def __init__(self, response: FakeResponse | Exception) -> None:
        self._response = response

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def stream(self, method: str, url: str):
        if isinstance(self._response, Exception):
            raise self._response
        return self._response


FEED_PAYLOAD = {
    "source_name": "Atlas Suprimentos",
    "currency": "BRL",
    "updated_at": "2026-07-10T12:00:00Z",
    "metadata": {
        "region": "south",
        "channel": "partner-feed",
    },
    "items": [
        {"sku": "HUB-USBC-7P", "name": "Hub USB-C 7 portas", "price": 219.9},
        {"sku": "CAB-USBC-2M", "name": "Cabo USB-C trançado 2 m", "price": 79.9},
        {"sku": "PSU-USBC-65", "name": "Fonte USB-C 65 W", "price": 189.0},
        {"sku": "ADP-DP-HDMI", "name": "Adaptador DisplayPort para HDMI", "price": 89.9},
    ],
}


def test_inspect_public_feed_success(client: TestClient) -> None:
    body = json.dumps(FEED_PAYLOAD).encode("utf-8")
    fake = FakeClient(FakeResponse(content=body))
    with patch("app.services.catalog_inspect.httpx.Client", return_value=fake):
        response = client.post(
            "/api/v1/catalog-sources/inspect",
            json={"url": "http://public-feed/catalog.json"},
        )
    assert response.status_code == 200
    data = response.json()
    assert data["source_name"] == "Atlas Suprimentos"
    assert data["currency"] == "BRL"
    assert data["item_count"] == 4
    assert len(data["preview"]) == 2
    assert data["metadata"]["region"] == "south"
    assert data["metadata"]["channel"] == "partner-feed"
    assert "job_id" in data

    job_response = client.get(f"/api/v1/import-jobs/{data['job_id']}")
    assert job_response.status_code == 200
    job = job_response.json()
    assert job["status"] == "completed"
    assert job["events_url"] == f"/api/v1/import-jobs/{data['job_id']}/events"


def test_inspect_invalid_json_without_stack_trace(client: TestClient) -> None:
    fake = FakeClient(FakeResponse(content=b"not-json"))
    with patch("app.services.catalog_inspect.httpx.Client", return_value=fake):
        response = client.post(
            "/api/v1/catalog-sources/inspect",
            json={"url": "http://public-feed/catalog.json"},
        )
    assert response.status_code == 502
    body = response.json()
    assert body["error"]["code"] == "invalid_feed_json"
    serialized = json.dumps(body).lower()
    assert "traceback" not in serialized
    assert "file \"" not in serialized


def test_inspect_timeout_returns_504(client: TestClient) -> None:
    fake = FakeClient(httpx.TimeoutException("timeout"))
    with patch("app.services.catalog_inspect.httpx.Client", return_value=fake):
        response = client.post(
            "/api/v1/catalog-sources/inspect",
            json={"url": "http://public-feed/catalog.json"},
        )
    assert response.status_code == 504
    body = response.json()
    assert body["error"]["code"] == "feed_timeout"


def test_inspect_preserves_feed_metadata(client: TestClient) -> None:
    payload = {
        "source_name": "Atlas Suprimentos",
        "currency": "BRL",
        "metadata": {"region": "south", "channel": "partner-feed", "batch": "A12"},
        "items": [{"sku": "X-1", "name": "Item", "price": 10}],
    }
    fake = FakeClient(FakeResponse(content=json.dumps(payload).encode("utf-8")))
    with patch("app.services.catalog_inspect.httpx.Client", return_value=fake):
        response = client.post(
            "/api/v1/catalog-sources/inspect",
            json={"url": "http://public-feed/catalog.json"},
        )
    assert response.status_code == 200
    assert response.json()["metadata"] == payload["metadata"]


def test_inspect_rejects_oversized_body(client: TestClient) -> None:
    oversized = b"{" + (b"a" * (129 * 1024)) + b"}"
    fake = FakeClient(FakeResponse(content=oversized, chunk_size=8192))
    with patch("app.services.catalog_inspect.httpx.Client", return_value=fake):
        response = client.post(
            "/api/v1/catalog-sources/inspect",
            json={"url": "http://public-feed/catalog.json"},
        )
    assert response.status_code == 502
    body = response.json()
    assert body["error"]["code"] == "feed_body_too_large"


def test_inspect_rejects_non_http_scheme(client: TestClient) -> None:
    response = client.post(
        "/api/v1/catalog-sources/inspect",
        json={"url": "file:///etc/passwd"},
    )
    assert response.status_code == 422
