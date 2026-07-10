#!/usr/bin/env bash
set -euo pipefail

root_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${root_dir}"

BASE_URL="${BASE_URL:-http://127.0.0.1:8000}"
FEED_URL="${FEED_URL:-http://127.0.0.1:8081}"

bash scripts/wait-for-api.sh

echo "[1/9] API health"
curl -fsS "${BASE_URL}/health" | grep -q '"status":"ok"'

echo "[2/9] Public feed health"
curl -fsS "${FEED_URL}/catalog.json" | grep -q 'Atlas Suprimentos'

echo "[3/9] List products"
products_json="$(curl -fsS "${BASE_URL}/api/v1/products")"
echo "${products_json}" | grep -q '"items"'
echo "${products_json}" | grep -q '"total"'

echo "[4/9] Get existing product"
product_id="$(printf '%s' "${products_json}" | python3 -c '
import json, sys
data = json.load(sys.stdin)
items = data.get("items") or []
if not items:
    raise SystemExit("no products available for smoke test")
print(items[0]["id"])
')"
curl -fsS "${BASE_URL}/api/v1/products/${product_id}" | grep -q '"sku"'

echo "[5/9] Create valid product"
sku="SMK-$(date +%s)-$RANDOM"
create_payload="$(cat <<EOF
{
  "sku": "${sku}",
  "name": "Cabo HDMI 2.1 smoke test",
  "price": 99.9,
  "stock": 5,
  "supplier": "Norte Componentes",
  "active": true
}
EOF
)"
create_response="$(curl -fsS \
  -X POST \
  "${BASE_URL}/api/v1/products" \
  -H 'Content-Type: application/json' \
  --data "${create_payload}")"
echo "${create_response}" | grep -q "${sku}"

echo "[6/9] Inspect public feed"
inspect_response="$(curl -fsS \
  -X POST \
  "${BASE_URL}/api/v1/catalog-sources/inspect" \
  -H 'Content-Type: application/json' \
  --data '{"url":"http://public-feed/catalog.json"}')"
echo "${inspect_response}" | grep -q 'Atlas Suprimentos'
job_id="$(printf '%s' "${inspect_response}" | python3 -c 'import json,sys; print(json.load(sys.stdin)["job_id"])')"

echo "[7/9] Get import job"
curl -fsS "${BASE_URL}/api/v1/import-jobs/${job_id}" | grep -q '"status":"completed"'

echo "[8/9] Web interface"
curl -fsS "${BASE_URL}/" | grep -q 'VendorBridge Catalog'

echo "[9/9] OpenAPI"
curl -fsS "${BASE_URL}/openapi.json" | grep -q 'VendorBridge Catalog API'

echo "Smoke test passed."
