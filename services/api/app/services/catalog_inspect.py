import json
import logging
from decimal import Decimal, InvalidOperation
from typing import Any
from urllib.parse import urlparse

import httpx
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.errors import AppError
from app.models import ImportJob
from app.repositories import jobs as jobs_repo

logger = logging.getLogger(__name__)


def _parse_url(url: str) -> tuple[str, str, int | None]:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        raise AppError(
            code="invalid_source_url",
            message="Only http and https URLs are supported",
            status_code=422,
            fields=[{"field": "url", "message": "Scheme must be http or https"}],
        )
    if not parsed.hostname:
        raise AppError(
            code="invalid_source_url",
            message="URL must include a hostname",
            status_code=422,
            fields=[{"field": "url", "message": "Hostname is required"}],
        )
    return parsed.scheme, parsed.hostname, parsed.port


def _normalize_feed(data: dict[str, Any], preview_limit: int) -> dict[str, Any]:
    items_raw = data.get("items")
    if not isinstance(items_raw, list):
        raise AppError(
            code="invalid_feed_payload",
            message="Feed payload is missing a valid items list",
            status_code=502,
        )

    preview: list[dict[str, Any]] = []
    for item in items_raw[:preview_limit]:
        if not isinstance(item, dict):
            continue
        sku = item.get("sku")
        name = item.get("name")
        price = item.get("price")
        if sku is None or name is None or price is None:
            continue
        try:
            price_value = Decimal(str(price))
        except (InvalidOperation, ValueError):
            continue
        preview.append(
            {
                "sku": str(sku),
                "name": str(name),
                "price": price_value,
            }
        )

    metadata = data.get("metadata")
    if metadata is not None and not isinstance(metadata, dict):
        metadata = None

    return {
        "source_name": str(data.get("source_name") or "Unknown source"),
        "currency": str(data.get("currency") or "BRL"),
        "item_count": len(items_raw),
        "preview": preview,
        "metadata": metadata,
    }


def inspect_catalog_source(
    db: Session,
    url: str,
    settings: Settings | None = None,
) -> tuple[ImportJob, dict[str, Any]]:
    settings = settings or get_settings()
    scheme, host, port = _parse_url(url)
    job = jobs_repo.create_job(db, url)
    jobs_repo.add_event(db, job, "request_started", {"url": url})
    db.commit()
    db.refresh(job)

    log_extra = {
        "destination_scheme": scheme,
        "destination_host": host,
        "destination_port": port or (443 if scheme == "https" else 80),
        "service": settings.service_name,
    }

    try:
        with httpx.Client(
            timeout=settings.inspect_timeout_seconds,
            follow_redirects=False,
            headers={"User-Agent": settings.user_agent},
        ) as client:
            with client.stream("GET", url) as response:
                content_type = response.headers.get("content-type")
                chunks: list[bytes] = []
                total = 0
                for chunk in response.iter_bytes():
                    total += len(chunk)
                    if total > settings.inspect_max_body_bytes:
                        jobs_repo.add_event(
                            db,
                            job,
                            "response_received",
                            {"http_status": response.status_code, "oversized": True},
                        )
                        jobs_repo.complete_job(
                            db,
                            job,
                            status="failed",
                            http_status=response.status_code,
                            content_type=content_type,
                            error_code="feed_body_too_large",
                            error_message="Feed response exceeded size limit",
                        )
                        logger.info(
                            "catalog inspect rejected oversized body",
                            extra={
                                **log_extra,
                                "upstream_status": response.status_code,
                                "response_bytes": total,
                            },
                        )
                        raise AppError(
                            code="feed_body_too_large",
                            message="Feed response exceeded size limit",
                            status_code=502,
                        )
                    chunks.append(chunk)

                body = b"".join(chunks)
                jobs_repo.add_event(
                    db,
                    job,
                    "response_received",
                    {"http_status": response.status_code},
                )
                logger.info(
                    "catalog inspect upstream response",
                    extra={
                        **log_extra,
                        "upstream_status": response.status_code,
                        "response_bytes": len(body),
                    },
                )

                if response.status_code >= 400:
                    jobs_repo.complete_job(
                        db,
                        job,
                        status="failed",
                        http_status=response.status_code,
                        content_type=content_type,
                        error_code="feed_http_error",
                        error_message="Feed source returned an error status",
                    )
                    raise AppError(
                        code="feed_http_error",
                        message="Feed source returned an error status",
                        status_code=502,
                    )

                try:
                    data = json.loads(body.decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError):
                    jobs_repo.complete_job(
                        db,
                        job,
                        status="failed",
                        http_status=response.status_code,
                        content_type=content_type,
                        error_code="invalid_feed_json",
                        error_message="Feed response is not valid JSON",
                    )
                    raise AppError(
                        code="invalid_feed_json",
                        message="Feed response is not valid JSON",
                        status_code=502,
                    ) from None

                if not isinstance(data, dict):
                    jobs_repo.complete_job(
                        db,
                        job,
                        status="failed",
                        http_status=response.status_code,
                        content_type=content_type,
                        error_code="invalid_feed_payload",
                        error_message="Feed payload must be a JSON object",
                    )
                    raise AppError(
                        code="invalid_feed_payload",
                        message="Feed payload must be a JSON object",
                        status_code=502,
                    )

                try:
                    normalized = _normalize_feed(data, settings.inspect_preview_limit)
                except AppError as exc:
                    jobs_repo.complete_job(
                        db,
                        job,
                        status="failed",
                        http_status=response.status_code,
                        content_type=content_type,
                        error_code=exc.code,
                        error_message=exc.message,
                    )
                    raise

                preview_serializable = [
                    {
                        "sku": item["sku"],
                        "name": item["name"],
                        "price": str(item["price"]),
                    }
                    for item in normalized["preview"]
                ]
                jobs_repo.add_event(
                    db,
                    job,
                    "inspection_completed",
                    {"item_count": normalized["item_count"]},
                )
                jobs_repo.complete_job(
                    db,
                    job,
                    status="completed",
                    http_status=response.status_code,
                    content_type=content_type,
                    item_count=normalized["item_count"],
                    source_name=normalized["source_name"],
                    currency=normalized["currency"],
                    feed_metadata=normalized["metadata"],
                    preview=preview_serializable,
                )
                return job, normalized

    except AppError:
        raise
    except httpx.TimeoutException:
        jobs_repo.add_event(db, job, "request_failed", {"reason": "timeout"})
        jobs_repo.complete_job(
            db,
            job,
            status="failed",
            error_code="feed_timeout",
            error_message="Timed out while contacting feed source",
        )
        logger.info("catalog inspect timeout", extra=log_extra)
        raise AppError(
            code="feed_timeout",
            message="Timed out while contacting feed source",
            status_code=504,
        ) from None
    except httpx.HTTPError:
        jobs_repo.add_event(db, job, "request_failed", {"reason": "connection_error"})
        jobs_repo.complete_job(
            db,
            job,
            status="failed",
            error_code="feed_connection_error",
            error_message="Unable to connect to feed source",
        )
        logger.info("catalog inspect connection error", extra=log_extra)
        raise AppError(
            code="feed_connection_error",
            message="Unable to connect to feed source",
            status_code=502,
        ) from None
