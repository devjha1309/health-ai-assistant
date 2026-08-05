#!/usr/bin/env bash
set -euo pipefail

API_URL="${API_URL:-http://localhost:8000}"
EMAIL="${DEMO_USER_EMAIL:-demo@vitacoach.app}"
PASSWORD="${DEMO_USER_PASSWORD:-VitaCoachDemo123!}"
FULL_NAME="${DEMO_USER_FULL_NAME:-VitaCoach Demo User}"

curl -fsS "${API_URL}/health" >/dev/null 2>&1 || "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/scripts/wait_for_services.sh"

echo "Seeding demo user ${EMAIL} ..."
register_status="$(curl -s -o /tmp/vitacoach_seed_response.json -w "%{http_code}" \
  -X POST "${API_URL}/api/v1/auth/register" \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"${EMAIL}\",\"password\":\"${PASSWORD}\",\"full_name\":\"${FULL_NAME}\"}")"

if [[ "${register_status}" == "201" ]]; then
  echo "Demo user created."
elif [[ "${register_status}" == "409" ]]; then
  echo "Demo user already exists."
else
  echo "Failed to seed demo user (HTTP ${register_status}):" >&2
  cat /tmp/vitacoach_seed_response.json >&2
  exit 1
fi

login_response="$(curl -fsS -X POST "${API_URL}/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"${EMAIL}\",\"password\":\"${PASSWORD}\"}")"

echo "Demo user login successful."
echo "${login_response}"
