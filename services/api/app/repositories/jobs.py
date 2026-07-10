import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.errors import AppError
from app.models import ImportJob, ImportJobEvent


def create_job(db: Session, source_url: str) -> ImportJob:
    job = ImportJob(source_url=source_url, status="pending")
    db.add(job)
    db.flush()
    return job


def add_event(
    db: Session,
    job: ImportJob,
    event_type: str,
    payload: dict[str, Any] | None = None,
) -> ImportJobEvent:
    event = ImportJobEvent(job_id=job.id, type=event_type, payload=payload or {})
    db.add(event)
    db.flush()
    return event


def complete_job(
    db: Session,
    job: ImportJob,
    *,
    status: str,
    http_status: int | None = None,
    content_type: str | None = None,
    item_count: int | None = None,
    source_name: str | None = None,
    currency: str | None = None,
    feed_metadata: dict[str, Any] | None = None,
    preview: list[dict[str, Any]] | None = None,
    error_code: str | None = None,
    error_message: str | None = None,
) -> ImportJob:
    job.status = status
    job.http_status = http_status
    job.content_type = content_type
    job.item_count = item_count
    job.source_name = source_name
    job.currency = currency
    job.feed_metadata = feed_metadata
    job.preview = preview
    job.error_code = error_code
    job.error_message = error_message
    job.completed_at = datetime.now(timezone.utc)
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


def get_job(db: Session, job_id: uuid.UUID) -> ImportJob:
    job = db.get(ImportJob, job_id)
    if job is None:
        raise AppError(
            code="import_job_not_found",
            message="Import job not found",
            status_code=404,
        )
    return job


def get_job_with_events(db: Session, job_id: uuid.UUID) -> ImportJob:
    stmt = (
        select(ImportJob)
        .where(ImportJob.id == job_id)
        .options(selectinload(ImportJob.events))
    )
    job = db.scalar(stmt)
    if job is None:
        raise AppError(
            code="import_job_not_found",
            message="Import job not found",
            status_code=404,
        )
    return job
