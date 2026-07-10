from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import AppError
from app.models import Product
from app.schemas import ProductCreate


def list_products(
    db: Session,
    *,
    limit: int,
    offset: int,
    search: str | None = None,
    supplier: str | None = None,
    active: bool | None = None,
) -> tuple[list[Product], int]:
    query = select(Product)
    count_query = select(func.count()).select_from(Product)

    if search:
        pattern = f"%{search.strip()}%"
        condition = or_(Product.sku.ilike(pattern), Product.name.ilike(pattern))
        query = query.where(condition)
        count_query = count_query.where(condition)

    if supplier:
        condition = Product.supplier.ilike(supplier.strip())
        query = query.where(condition)
        count_query = count_query.where(condition)

    if active is not None:
        query = query.where(Product.active.is_(active))
        count_query = count_query.where(Product.active.is_(active))

    total = db.scalar(count_query) or 0
    items = list(
        db.scalars(
            query.order_by(Product.id).limit(limit).offset(offset)
        ).all()
    )
    return items, total


def get_product(db: Session, product_id: int) -> Product:
    product = db.get(Product, product_id)
    if product is None:
        raise AppError(
            code="product_not_found",
            message="Product not found",
            status_code=404,
        )
    return product


def create_product(db: Session, payload: ProductCreate) -> Product:
    product = Product(
        sku=payload.sku,
        name=payload.name,
        price=payload.price,
        stock=payload.stock,
        supplier=payload.supplier,
        active=payload.active,
    )
    db.add(product)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise AppError(
            code="sku_conflict",
            message="A product with this SKU already exists",
            status_code=409,
        ) from None
    db.refresh(product)
    return product


def search_products_legacy(db: Session, query: str, *, limit: int = 50) -> list[Product]:
    pattern = f"%{query.strip()}%"
    stmt = (
        select(Product)
        .where(or_(Product.sku.ilike(pattern), Product.name.ilike(pattern)))
        .order_by(Product.id)
        .limit(limit)
    )
    return list(db.scalars(stmt).all())
