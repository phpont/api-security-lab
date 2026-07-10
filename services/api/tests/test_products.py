from fastapi.testclient import TestClient

from app.models import Product


def test_create_product_valid(client: TestClient, product_payload: dict) -> None:
    response = client.post("/api/v1/products", json=product_payload)
    assert response.status_code == 201
    body = response.json()
    assert body["sku"] == product_payload["sku"]
    assert body["name"] == product_payload["name"]
    assert "id" in body
    assert response.headers.get("x-request-id")


def test_create_product_invalid_price_type(
    client: TestClient,
    product_payload: dict,
) -> None:
    product_payload["price"] = "valor-indefinido"
    response = client.post("/api/v1/products", json=product_payload)
    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "validation_error"
    assert body["error"]["fields"]


def test_create_product_missing_sku(client: TestClient, product_payload: dict) -> None:
    del product_payload["sku"]
    response = client.post("/api/v1/products", json=product_payload)
    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "validation_error"
    fields = {item["field"] for item in body["error"]["fields"]}
    assert "sku" in fields


def test_create_product_negative_stock(
    client: TestClient,
    product_payload: dict,
) -> None:
    product_payload["stock"] = -4
    response = client.post("/api/v1/products", json=product_payload)
    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "validation_error"


def test_create_product_unknown_field(
    client: TestClient,
    product_payload: dict,
) -> None:
    product_payload["warehouse_code"] = "WH-01"
    response = client.post("/api/v1/products", json=product_payload)
    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "validation_error"


def test_get_product_not_found(client: TestClient) -> None:
    response = client.get("/api/v1/products/999999")
    assert response.status_code == 404
    body = response.json()
    assert body["error"]["code"] == "product_not_found"
    assert "traceback" not in str(body).lower()


def test_create_product_duplicate_sku(
    client: TestClient,
    existing_product: Product,
) -> None:
    payload = {
        "sku": existing_product.sku,
        "name": "Produto duplicado",
        "price": "10.00",
        "stock": 1,
        "supplier": "Norte Componentes",
        "active": True,
    }
    response = client.post("/api/v1/products", json=payload)
    assert response.status_code == 409
    body = response.json()
    assert body["error"]["code"] == "sku_conflict"
