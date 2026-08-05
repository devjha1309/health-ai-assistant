from datetime import datetime, timezone
from uuid import UUID

from src.domain.entities.user import User
from src.domain.interfaces.goal_repository import GoalRepository
from src.domain.interfaces.meal_repository import MealRepository
from src.domain.interfaces.tracking_repository import TrackingRepository


class DashboardUseCases:
    def __init__(
        self,
        meal_repo: MealRepository,
        tracking_repo: TrackingRepository,
        goal_repo: GoalRepository,
    ) -> None:
        self._meal_repo = meal_repo
        self._tracking_repo = tracking_repo
        self._goal_repo = goal_repo

    async def get_progress(self, user: User) -> dict:
        now = datetime.now(timezone.utc)
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        end = start.replace(hour=23, minute=59, second=59)

        meals = await self._meal_repo.list_by_user(user.id, start, end)
        water_logs = await self._tracking_repo.list_water_logs(user.id, start, end)
        step_logs = await self._tracking_repo.list_step_logs(user.id, start, end)
        weight_logs = await self._tracking_repo.list_weight_logs(user.id)
        goals = await self._goal_repo.list_by_user(user.id, "active")

        calories_today = sum(m.total_calories for m in meals)
        water_today = sum(w.amount_ml for w in water_logs)
        steps_today = sum(s.steps for s in step_logs)

        calorie_target = user.daily_calorie_target or 2000
        water_target = user.daily_water_target_ml or 2500
        step_target = user.daily_step_target or 10000

        return {
            "today": {
                "calories": {
                    "consumed": calories_today,
                    "target": calorie_target,
                    "progress_pct": round(calories_today / calorie_target * 100, 1),
                },
                "water": {
                    "consumed_ml": water_today,
                    "target_ml": water_target,
                    "progress_pct": round(water_today / water_target * 100, 1),
                },
                "steps": {
                    "count": steps_today,
                    "target": step_target,
                    "progress_pct": round(steps_today / step_target * 100, 1),
                },
            },
            "weight": {
                "current_kg": weight_logs[0].weight_kg if weight_logs else user.weight_kg,
                "history": [
                    {"date": w.logged_at.isoformat(), "weight_kg": w.weight_kg}
                    for w in weight_logs[:30]
                ],
            },
            "active_goals": [
                {
                    "id": str(g.id),
                    "title": g.title,
                    "type": g.goal_type,
                    "current": g.current_value,
                    "target": g.target_value,
                    "unit": g.unit,
                    "progress_pct": (
                        (g.current_value / g.target_value * 100)
                        if g.target_value and g.target_value > 0
                        else 0
                    ),
                }
                for g in goals
            ],
        }
