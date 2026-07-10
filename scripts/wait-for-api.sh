#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${BASE_URL:-http://127.0.0.1:8000}"
TIMEOUT_SECONDS="${TIMEOUT_SECONDS:-60}"
INTERVAL_SECONDS="${INTERVAL_SECONDS:-2}"

deadline=$((SECONDS + TIMEOUT_SECONDS))

echo "Waiting for API health at ${BASE_URL}/health (timeout: ${TIMEOUT_SECONDS}s)..."

while (( SECONDS < deadline )); do
  if curl -fsS "${BASE_URL}/health" >/dev/null 2>&1; then
    echo "API is ready."
    exit 0
  fi
  sleep "${INTERVAL_SECONDS}"
done

echo "Timed out waiting for API at ${BASE_URL}/health" >&2
exit 1
