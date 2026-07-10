from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.repositories import jobs as jobs_repo
from app.schemas import ImportJobEventItem, ImportJobEventsResponse, ImportJobResponse

router = APIRouter(prefix="/api/v1/import-jobs", tags=["import-jobs"])


@router.get("/{job_id}", response_model=ImportJobResponse)
def get_import_job(job_id: UUID, db: Session = Depends(get_db)) -> ImportJobResponse:
    job = jobs_repo.get_job(db, job_id)
    return ImportJobResponse(
        id=job.id,
        source_url=job.source_url,
        status=job.status,
        http_status=job.http_status,
        content_type=job.content_type,
        item_count=job.item_count,
        created_at=job.created_at,
        completed_at=job.completed_at,
        events_url=f"/api/v1/import-jobs/{job.id}/events",
    )


@router.get(
    "/{job_id}/events",
    response_model=ImportJobEventsResponse,
    include_in_schema=False,
)
def get_import_job_events(
    job_id: UUID,
    db: Session = Depends(get_db),
) -> ImportJobEventsResponse:
    job = jobs_repo.get_job_with_events(db, job_id)
    events: list[ImportJobEventItem] = []
    for event in job.events:
        payload = event.payload or {}
        events.append(
            ImportJobEventItem(
                type=event.type,
                created_at=event.created_at,
                http_status=payload.get("http_status"),
                item_count=payload.get("item_count"),
            )
        )
    return ImportJobEventsResponse(job_id=job.id, events=events)
