from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ProductCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sku: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=200)
    price: Decimal = Field(ge=0)
    stock: int = Field(ge=0)
    supplier: str = Field(min_length=1, max_length=120)
    active: bool = True

    @field_validator("sku", "name", "supplier")
    @classmethod
    def strip_non_empty(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("must not be empty")
        return stripped


class ProductRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sku: str
    name: str
    price: Decimal
    stock: int
    supplier: str
    active: bool
    created_at: datetime


class ProductListResponse(BaseModel):
    items: list[ProductRead]
    limit: int
    offset: int
    total: int


class HealthResponse(BaseModel):
    status: str
    service: str


class CatalogInspectRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    url: str = Field(min_length=1, max_length=2048)


class CatalogPreviewItem(BaseModel):
    sku: str
    name: str
    price: Decimal


class CatalogInspectResponse(BaseModel):
    job_id: UUID
    source_url: str
    source_name: str
    currency: str
    item_count: int
    preview: list[CatalogPreviewItem]
    metadata: dict[str, Any] | None = None


class ImportJobResponse(BaseModel):
    id: UUID
    source_url: str
    status: str
    http_status: int | None
    content_type: str | None
    item_count: int | None
    created_at: datetime
    completed_at: datetime | None
    events_url: str


class RuntimeInfo(BaseModel):
    service: str
    version: str
    environment: str
    database: str
    features: list[str]


class ImportJobEventItem(BaseModel):
    type: str
    created_at: datetime
    http_status: int | None = None
    item_count: int | None = None


class ImportJobEventsResponse(BaseModel):
    job_id: UUID
    events: list[ImportJobEventItem]


class LegacyLookupBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(min_length=1, max_length=200)


class LegacyLookupResponse(BaseModel):
    results: list[dict[str, Any]]
    count: int
    deprecated: bool = True


class ErrorField(BaseModel):
    field: str
    message: str


class ErrorBody(BaseModel):
    code: str
    message: str
    fields: list[ErrorField] | None = None
    request_id: str


class ErrorResponse(BaseModel):
    error: ErrorBody
