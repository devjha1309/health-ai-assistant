from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from src.application.dto.report_dto import DailySummaryDTO, WeeklyReportDTO
from src.domain.entities.health_report import HealthReport
from src.domain.entities.user import User
from src.domain.interfaces.goal_repository import GoalRepository
from src.domain.interfaces.meal_repository import MealRepository
from src.domain.interfaces.tracking_repository import TrackingRepository
from src.infrastructure.database.repositories.report_repository import HealthReportRepository


class ReportUseCases:
    def __init__(
        self,
        meal_repo: MealRepository,
        tracking_repo: TrackingRepository,
        goal_repo: GoalRepository,
        health_report_repo: HealthReportRepository,
    ) -> None:
        self._meal_repo = meal_repo
        self._tracking_repo = tracking_repo
        self._goal_repo = goal_repo
        self._health_report_repo = health_report_repo

    async def daily_summary(self, user: User, date: datetime | None = None) -> DailySummaryDTO:
        target_date = date or datetime.now(timezone.utc)
        start = target_date.replace(hour=0, minute=0, second=0, microsecond=0)
        end = start + timedelta(days=1)

        meals = await self._meal_repo.list_by_user(user.id, start, end)
        water_logs = await self._tracking_repo.list_water_logs(user.id, start, end)
        step_logs = await self._tracking_repo.list_step_logs(user.id, start, end)
        weight_logs = await self._tracking_repo.list_weight_logs(user.id, start, end)
        workouts = await self._tracking_repo.list_workouts(user.id, start, end)

        return DailySummaryDTO(
            date=start,
            calories_consumed=sum(m.total_calories for m in meals),
            calories_target=user.daily_calorie_target or 2000,
            water_ml=sum(w.amount_ml for w in water_logs),
            water_target_ml=user.daily_water_target_ml or 2500,
            steps=sum(s.steps for s in step_logs),
            steps_target=user.daily_step_target or 10000,
            workouts_count=len(workouts),
            weight_kg=weight_logs[0].weight_kg if weight_logs else user.weight_kg,
        )

    async def weekly_report(self, user: User) -> WeeklyReportDTO:
        now = datetime.now(timezone.utc)
        start = now - timedelta(days=7)
        end = now

        meals = await self._meal_repo.list_by_user(user.id, start, end)
        water_logs = await self._tracking_repo.list_water_logs(user.id, start, end)
        step_logs = await self._tracking_repo.list_step_logs(user.id, start, end)
        weight_logs = await self._tracking_repo.list_weight_logs(user.id, start, end)
        workouts = await self._tracking_repo.list_workouts(user.id, start, end)
        goals = await self._goal_repo.list_by_user(user.id, "active")

        days = 7
        avg_calories = sum(m.total_calories for m in meals) / days if meals else 0
        avg_water = int(sum(w.amount_ml for w in water_logs) / days) if water_logs else 0
        avg_steps = int(sum(s.steps for s in step_logs) / days) if step_logs else 0

        weight_change = None
        if len(weight_logs) >= 2:
            weight_change = weight_logs[0].weight_kg - weight_logs[-1].weight_kg

        goals_progress = [
            {
                "title": g.title,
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
        ]

        highlights = []
        if avg_steps >= (user.daily_step_target or 10000):
            highlights.append("Great step count this week!")
        if avg_water >= (user.daily_water_target_ml or 2000):
            highlights.append("Excellent hydration habits!")
        if len(workouts) >= 3:
            highlights.append(f"Completed {len(workouts)} workouts this week!")

        return WeeklyReportDTO(
            period_start=start,
            period_end=end,
            avg_calories=avg_calories,
            avg_water_ml=avg_water,
            avg_steps=avg_steps,
            workouts_completed=len(workouts),
            weight_change_kg=weight_change,
            goals_progress=goals_progress,
            highlights=highlights,
        )

    async def list_health_reports(self, user_id: UUID, report_type: str | None = None) -> list[HealthReport]:
        return await self._health_report_repo.list_by_user(user_id, report_type)

    async def get_health_report(self, report_id: UUID, user_id: UUID) -> HealthReport:
        report = await self._health_report_repo.get_by_id(report_id)
        if not report or report.user_id != user_id:
            from src.core.exceptions import NotFoundError

            raise NotFoundError("HealthReport", str(report_id))
        return report

    async def create_health_report_from_weekly(self, user: User) -> HealthReport:
        weekly = await self.weekly_report(user)
        now = datetime.now(timezone.utc)
        report = HealthReport(
            id=uuid4(),
            user_id=user.id,
            report_type="weekly",
            period_start=weekly.period_start,
            period_end=weekly.period_end,
            summary=f"Average {weekly.avg_calories:.0f} cal/day, {weekly.avg_steps} steps/day",
            metrics={
                "avg_calories": weekly.avg_calories,
                "avg_water_ml": weekly.avg_water_ml,
                "avg_steps": weekly.avg_steps,
                "workouts_completed": weekly.workouts_completed,
                "weight_change_kg": weekly.weight_change_kg,
            },
            recommendations=weekly.highlights,
            score=min(100, weekly.avg_steps / 100),
            created_at=now,
        )
        return await self._health_report_repo.create(report)
