#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
API_URL="${API_URL:-http://localhost:8000}"
KNOWLEDGE_DIR="${KNOWLEDGE_DIR:-${ROOT_DIR}/knowledge}"

"${ROOT_DIR}/scripts/wait_for_services.sh"

echo "Ingesting knowledge from ${KNOWLEDGE_DIR} via VitaCoach API ..."
response="$(curl -fsS -X POST "${API_URL}/api/v1/ingest/knowledge")"
echo "${response}"
echo "Knowledge ingestion complete."
