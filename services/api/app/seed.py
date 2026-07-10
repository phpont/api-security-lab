from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Product

SEED_PRODUCTS = [
    {
        "sku": "CAB-USBC-2M",
        "name": "Cabo USB-C trançado 2 m",
        "price": Decimal("79.90"),
        "stock": 35,
        "supplier": "Norte Componentes",
        "active": True,
    },
    {
        "sku": "HUB-USBC-7P",
        "name": "Hub USB-C 7 portas",
        "price": Decimal("219.90"),
        "stock": 18,
        "supplier": "Atlas Suprimentos",
        "active": True,
    },
    {
        "sku": "PSU-USBC-65",
        "name": "Fonte USB-C 65 W",
        "price": Decimal("189.00"),
        "stock": 42,
        "supplier": "Linha Sete Distribuição",
        "active": True,
    },
    {
        "sku": "MNT-ARM-01",
        "name": "Suporte articulado para monitor",
        "price": Decimal("329.90"),
        "stock": 14,
        "supplier": "Vértice Eletrônicos",
        "active": True,
    },
    {
        "sku": "KBD-ABNT-CMP",
        "name": "Teclado compacto ABNT2",
        "price": Decimal("249.50"),
        "stock": 27,
        "supplier": "Norte Componentes",
        "active": True,
    },
    {
        "sku": "ADP-DP-HDMI",
        "name": "Adaptador DisplayPort para HDMI",
        "price": Decimal("89.90"),
        "stock": 56,
        "supplier": "Atlas Suprimentos",
        "active": True,
    },
]


def seed_products(db: Session) -> int:
    created = 0
    for item in SEED_PRODUCTS:
        exists = db.scalar(select(Product.id).where(Product.sku == item["sku"]))
        if exists is not None:
            continue
        db.add(Product(**item))
        created += 1
    if created:
        db.commit()
    return created
