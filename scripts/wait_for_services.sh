#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
API_URL="${API_URL:-http://localhost:8000}"

echo "Waiting for VitaCoach API at ${API_URL}/health ..."
for _ in $(seq 1 60); do
  if curl -fsS "${API_URL}/health" >/dev/null 2>&1; then
    echo "API is ready."
    exit 0
  fi
  sleep 2
done

echo "API did not become ready in time." >&2
exit 1
