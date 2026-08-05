from uuid import UUID

from src.domain.entities.user import User
from src.domain.interfaces.llm_provider import LLMProvider


_DEFAULT_RECS = [
    {
        "name": "Morning Walk",
        "type": "cardio",
        "duration_minutes": 30,
        "description": "A brisk 30-minute walk to boost cardiovascular health.",
    },
    {
        "name": "Bodyweight Circuit",
        "type": "strength",
        "duration_minutes": 25,
        "description": "Push-ups, squats, and planks for full-body strength.",
    },
    {
        "name": "Yoga Stretch",
        "type": "flexibility",
        "duration_minutes": 20,
        "description": "Gentle yoga flow for flexibility and recovery.",
    },
]


def _normalize_recommendations(raw: object) -> list[dict]:
    items: list = []
    if isinstance(raw, dict):
        maybe = raw.get("recommendations") or raw.get("workouts") or raw.get("items")
        if isinstance(maybe, list):
            items = maybe
        elif all(k in raw for k in ("name", "type")):
            items = [raw]
    elif isinstance(raw, list):
        items = raw

    normalized: list[dict] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or item.get("title") or "").strip()
        if not name:
            continue
        try:
            duration = int(item.get("duration_minutes") or item.get("duration") or 30)
        except (TypeError, ValueError):
            duration = 30
        normalized.append(
            {
                "name": name,
                "type": str(item.get("type") or item.get("workout_type") or "general"),
                "duration_minutes": max(duration, 5),
                "description": str(
                    item.get("description")
                    or item.get("notes")
                    or f"Recommended {name} session."
                ),
            }
        )
    return normalized or list(_DEFAULT_RECS)


class WorkoutUseCases:
    def __init__(
        self,
        tracking_use_cases: object,
        llm_provider: LLMProvider | None = None,
    ) -> None:
        self._tracking = tracking_use_cases
        self._llm_provider = llm_provider

    async def get_recommendations(self, user: User) -> list[dict]:
        if self._llm_provider:
            try:
                result = await self._llm_provider.structured_output(
                    f"Generate 3 workout recommendations for a user with "
                    f"activity level: {user.activity_level}, "
                    f"weight: {user.weight_kg}kg, gender: {user.gender}",
                    {
                        "recommendations": [
                            {
                                "name": "string",
                                "type": "string",
                                "duration_minutes": "number",
                                "description": "string",
                            }
                        ]
                    },
                    system=(
                        "You are a fitness coach. Provide safe, personalized workout "
                        "recommendations as JSON."
                    ),
                )
                return _normalize_recommendations(result)
            except Exception:  # noqa: BLE001
                return list(_DEFAULT_RECS)
        return list(_DEFAULT_RECS)

    async def log_workout(self, user_id: UUID, dto) -> object:
        return await self._tracking.log_workout(user_id, dto)

    async def list_workouts(self, user_id: UUID, **kwargs) -> list:
        return await self._tracking.list_workouts(user_id, **kwargs)

    async def get_workout(self, workout_id: UUID, user_id: UUID) -> object:
        return await self._tracking.get_workout(workout_id, user_id)

    async def delete_workout(self, workout_id: UUID, user_id: UUID) -> bool:
        return await self._tracking.delete_workout(workout_id, user_id)
