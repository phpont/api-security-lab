FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml /app/pyproject.toml
RUN pip install --upgrade pip \
    && pip install \
        "fastapi>=0.115.0" \
        "uvicorn[standard]>=0.32.0" \
        "sqlalchemy>=2.0.36" \
        "psycopg[binary]>=3.2.3" \
        "alembic>=1.14.0" \
        "httpx>=0.28.0" \
        "pydantic>=2.10.0" \
        "pydantic-settings>=2.6.0" \
        "pytest>=8.3.0" \
        "pytest-asyncio>=0.24.0" \
        "ruff>=0.8.0"

COPY services/api/alembic.ini /app/alembic.ini
COPY services/api/migrations /app/migrations
COPY services/api/app /app/app
COPY services/api/tests /app/tests
COPY services/api/entrypoint.sh /app/entrypoint.sh

RUN chmod +x /app/entrypoint.sh

EXPOSE 8000

CMD ["/app/entrypoint.sh"]
