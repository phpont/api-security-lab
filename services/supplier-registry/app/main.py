import json
import logging
import sys
import time
from datetime import datetime, timezone

from fastapi import FastAPI, Request
from starlette.middleware.base import BaseHTTPMiddleware

logging.basicConfig(
    stream=sys.stdout,
    level=logging.INFO,
    format="%(message)s",
)
logger = logging.getLogger("supplier-registry")

app = FastAPI(title="Supplier Registry", docs_url=None, redoc_url=None, openapi_url=None)

PRIORITY_CATALOG = {
    "source_name": "Registro Interno de Fornecedores",
    "currency": "BRL",
    "updated_at": "2026-07-10T12:30:00Z",
    "metadata": {
        "visibility": "internal",
        "registry_reference": "VB-INT-7F4C2A",
        "distribution_zone": "backplane",
    },
    "items": [
        {
            "sku": "CTRL-DOCK-09",
            "name": "Controlador de doca série 09",
            "price": 1840.0,
        },
        {
            "sku": "RACK-PDU-12",
            "name": "PDU horizontal 12 tomadas",
            "price": 980.5,
        },
        {
            "sku": "SW-CORE-24",
            "name": "Switch core 24 portas gerenciável",
            "price": 4120.0,
        },
    ],
}


class AccessLogMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        started = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
        client_host = request.client.host if request.client else None
        logger.info(
            json.dumps(
                {
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "service": "supplier-registry",
                    "method": request.method,
                    "path": request.url.path,
                    "client_host": client_host,
                    "status_code": response.status_code,
                    "elapsed_ms": elapsed_ms,
                },
                ensure_ascii=True,
            )
        )
        return response


app.add_middleware(AccessLogMiddleware)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "supplier-registry"}


@app.get("/feeds/priority-catalog.json")
def priority_catalog() -> dict:
    return PRIORITY_CATALOG
