from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import CatalogInspectRequest, CatalogInspectResponse, CatalogPreviewItem
from app.services.catalog_inspect import inspect_catalog_source

router = APIRouter(prefix="/api/v1/catalog-sources", tags=["catalog-sources"])


@router.post("/inspect", response_model=CatalogInspectResponse)
def inspect_catalog_source_route(
    payload: CatalogInspectRequest,
    db: Session = Depends(get_db),
) -> CatalogInspectResponse:
    job, normalized = inspect_catalog_source(db, payload.url)
    return CatalogInspectResponse(
        job_id=job.id,
        source_url=payload.url,
        source_name=normalized["source_name"],
        currency=normalized["currency"],
        item_count=normalized["item_count"],
        preview=[
            CatalogPreviewItem(
                sku=item["sku"],
                name=item["name"],
                price=item["price"],
            )
            for item in normalized["preview"]
        ],
        metadata=normalized["metadata"],
    )
