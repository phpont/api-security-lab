from fastapi import APIRouter

from app.config import get_settings
from app.schemas import RuntimeInfo

router = APIRouter(prefix="/api/v1/ops", tags=["ops"])


@router.get("/runtime", response_model=RuntimeInfo, include_in_schema=False)
def runtime_info() -> RuntimeInfo:
    settings = get_settings()
    return RuntimeInfo(
        service=settings.service_name,
        version=settings.app_version,
        environment=settings.app_env,
        database="postgresql",
        features=["catalog-preview", "import-events", "legacy-lookup"],
    )
