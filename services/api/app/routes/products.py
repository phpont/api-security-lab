from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.repositories import products as products_repo
from app.schemas import ProductCreate, ProductListResponse, ProductRead

router = APIRouter(prefix="/api/v1/products", tags=["products"])


@router.get("", response_model=ProductListResponse)
def list_products(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    search: str | None = Query(default=None, max_length=200),
    supplier: str | None = Query(default=None, max_length=120),
    active: bool | None = Query(default=None),
    db: Session = Depends(get_db),
) -> ProductListResponse:
    items, total = products_repo.list_products(
        db,
        limit=limit,
        offset=offset,
        search=search,
        supplier=supplier,
        active=active,
    )
    return ProductListResponse(
        items=[ProductRead.model_validate(item) for item in items],
        limit=limit,
        offset=offset,
        total=total,
    )


@router.get("/{product_id}", response_model=ProductRead)
def get_product(product_id: int, db: Session = Depends(get_db)) -> ProductRead:
    product = products_repo.get_product(db, product_id)
    return ProductRead.model_validate(product)


@router.post("", response_model=ProductRead, status_code=status.HTTP_201_CREATED)
def create_product(payload: ProductCreate, db: Session = Depends(get_db)) -> ProductRead:
    product = products_repo.create_product(db, payload)
    return ProductRead.model_validate(product)
