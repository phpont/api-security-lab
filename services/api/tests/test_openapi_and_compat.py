from fastapi.testclient import TestClient


def test_openapi_excludes_undocumented_routes(client: TestClient) -> None:
    response = client.get("/openapi.json")
    assert response.status_code == 200
    paths = response.json().get("paths", {})
    assert "/api/v1/ops/runtime" not in paths
    assert "/api/compat/catalog/lookup" not in paths
    event_paths = [path for path in paths if path.endswith("/events")]
    assert event_paths == []


def test_legacy_lookup_get(client: TestClient) -> None:
    response = client.get("/api/compat/catalog/lookup", params={"q": "usb"})
    assert response.status_code == 200
    body = response.json()
    assert body["deprecated"] is True
    assert "results" in body
    assert "count" in body
    assert response.headers.get("deprecation") == "true"
    assert "31 Oct 2026" in response.headers.get("sunset", "")


def test_legacy_lookup_post(client: TestClient) -> None:
    response = client.post("/api/compat/catalog/lookup", json={"query": "usb"})
    assert response.status_code == 200
    body = response.json()
    assert body["deprecated"] is True
    assert isinstance(body["results"], list)


def test_legacy_lookup_put_method_not_allowed(client: TestClient) -> None:
    response = client.put("/api/compat/catalog/lookup")
    assert response.status_code == 405
