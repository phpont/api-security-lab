#!/usr/bin/env bash
set -euo pipefail

echo "Running database migrations..."
alembic upgrade head

echo "Seeding catalog data..."
python - <<'PY'
from app.database import SessionLocal
from app.seed import seed_products

db = SessionLocal()
try:
    created = seed_products(db)
    print(f"Seed complete ({created} new products)")
finally:
    db.close()
PY

echo "Starting VendorBridge Catalog API..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
