from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.repositories import products as products_repo
from app.schemas import LegacyLookupBody

router = APIRouter(prefix="/api/compat/catalog", tags=["compat"])

DEPRECATION_HEADERS = {
    "Deprecation": "true",
    "Sunset": "Sat, 31 Oct 2026 00:00:00 GMT",
}


def _legacy_response(db: Session, query: str) -> JSONResponse:
    products = products_repo.search_products_legacy(db, query)
    results = [
        {
            "sku": product.sku,
            "name": product.name,
            "supplier": product.supplier,
            "price": str(product.price),
            "stock": product.stock,
        }
        for product in products
    ]
    return JSONResponse(
        content={
            "results": results,
            "count": len(results),
            "deprecated": True,
        },
        headers=DEPRECATION_HEADERS,
    )


@router.get("/lookup", include_in_schema=False)
def legacy_lookup_get(
    q: str = Query(min_length=1, max_length=200),
    db: Session = Depends(get_db),
) -> JSONResponse:
    return _legacy_response(db, q)


@router.post("/lookup", include_in_schema=False)
def legacy_lookup_post(
    payload: LegacyLookupBody,
    db: Session = Depends(get_db),
) -> JSONResponse:
    return _legacy_response(db, payload.query)
