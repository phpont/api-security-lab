import uuid
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.main import app
from app.models import Product


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def db() -> Generator[Session, None, None]:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def unique_sku() -> str:
    return f"TST-{uuid.uuid4().hex[:10].upper()}"


@pytest.fixture
def product_payload(unique_sku: str) -> dict:
    return {
        "sku": unique_sku,
        "name": "Mouse óptico USB silencioso",
        "price": "129.90",
        "stock": 20,
        "supplier": "Linha Sete Distribuição",
        "active": True,
    }


@pytest.fixture
def existing_product(db: Session, unique_sku: str) -> Product:
    product = Product(
        sku=unique_sku,
        name="Webcam Full HD 1080p",
        price="259.00",
        stock=9,
        supplier="Vértice Eletrônicos",
        active=True,
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return product
