#!/usr/bin/env python3
"""End-to-end probe of VitaCoach API features."""
from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000/api/v1"


def req(method: str, path: str, token: str | None = None, body: dict | None = None, timeout: int = 90):
    data = None if body is None else json.dumps(body).encode()
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(f"{BASE}{path}", data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as resp:
            raw = resp.read().decode()
            return resp.status, json.loads(raw) if raw else None
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode()
        try:
            payload = json.loads(raw) if raw else None
        except json.JSONDecodeError:
            payload = raw
        return exc.code, payload
    except Exception as exc:  # noqa: BLE001
        return 0, str(exc)


def show(label: str, status: int, payload) -> None:
    text = str(payload)
    if len(text) > 220:
        text = text[:220] + "…"
    print(f"{status:>3} {label} | {text}")


def main() -> int:
    status, login = req("POST", "/auth/login", body={
        "email": "demo@vitacoach.app",
        "password": "VitaCoachDemo123!",
    })
    show("login", status, login)
    if status != 200 or not isinstance(login, dict) or "access_token" not in login:
        return 1
    token = login["access_token"]

    checks = [
        ("GET", "/users/me", None),
        ("GET", "/dashboard/progress", None),
        ("GET", "/goals", None),
        ("GET", "/tracking/water", None),
        ("GET", "/tracking/steps", None),
        ("GET", "/tracking/weight", None),
        ("GET", "/meals", None),
        ("GET", "/workouts", None),
        ("GET", "/workouts/recommendations", None),
        ("GET", "/reports/daily", None),
        ("GET", "/reports/weekly", None),
        ("GET", "/reports/health", None),
        ("GET", "/subscriptions/plans", None),
        ("GET", "/subscriptions/me", None),
        ("GET", "/notifications", None),
        ("GET", "/chat/conversations", None),
    ]
    for method, path, body in checks:
        st, payload = req(method, path, token=token, body=body)
        show(f"{method} {path}", st, payload)

    st, payload = req("POST", "/goals", token=token, body={
        "title": "Probe goal",
        "description": "auto",
        "goal_type": "fitness",
        "target_value": 10000,
        "current_value": 0,
        "unit": "steps",
        "end_date": None,
    })
    show("POST /goals", st, payload)

    st, payload = req("POST", "/workouts", token=token, body={
        "name": "Probe Run",
        "workout_type": "cardio",
        "duration_minutes": 25,
        "calories_burned": 200,
        "notes": "probe",
        "exercises": [],
    })
    show("POST /workouts", st, payload)

    st, payload = req("POST", "/tracking/water", token=token, body={"amount_ml": 200})
    show("POST /tracking/water", st, payload)
    st, payload = req("POST", "/tracking/steps", token=token, body={"steps": 500})
    show("POST /tracking/steps", st, payload)
    st, payload = req("POST", "/tracking/weight", token=token, body={"weight_kg": 72.1})
    show("POST /tracking/weight", st, payload)

    st, payload = req("POST", "/diet/plan", token=token, body={
        "goal": "balanced nutrition",
        "dietary_restrictions": [],
        "calorie_target": 1800,
        "days": 3,
    }, timeout=120)
    show("POST /diet/plan", st, payload)

    st, payload = req("POST", "/reports/health/generate", token=token, body={"report_type": "weekly"}, timeout=120)
    show("POST /reports/health/generate", st, payload)

    st, payload = req("POST", "/meals", token=token, body={
        "name": "Probe Salad",
        "meal_type": "lunch",
        "notes": "probe",
        "items": [{"name": "Salad", "quantity": 1, "unit": "bowl", "calories": 350, "protein_g": 12, "carbs_g": 30, "fat_g": 15}],
    })
    show("POST /meals", st, payload)

    st, payload = req("POST", "/meals/recognize", token=token, body={
        "description": "two boiled eggs and toast",
    }, timeout=120)
    show("POST /meals/recognize", st, payload)

    return 0


if __name__ == "__main__":
    sys.exit(main())
