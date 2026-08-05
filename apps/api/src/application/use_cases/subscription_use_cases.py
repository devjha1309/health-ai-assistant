from datetime import datetime, timezone
from uuid import UUID, uuid4

from src.application.dto.subscription_dto import PLAN_FEATURES, SubscribeDTO, UpdateSubscriptionDTO
from src.core.exceptions import NotFoundError
from src.domain.entities.subscription import Subscription
from src.domain.interfaces.subscription_repository import SubscriptionRepository


class SubscriptionUseCases:
    def __init__(self, subscription_repo: SubscriptionRepository) -> None:
        self._subscription_repo = subscription_repo

    async def get_plans(self) -> dict:
        return PLAN_FEATURES

    async def get_subscription(self, user_id: UUID) -> Subscription | None:
        return await self._subscription_repo.get_by_user(user_id)

    async def subscribe(self, user_id: UUID, dto: SubscribeDTO) -> Subscription:
        if dto.plan not in PLAN_FEATURES:
            from src.core.exceptions import ValidationError

            raise ValidationError(f"Invalid plan: {dto.plan}")

        existing = await self._subscription_repo.get_by_user(user_id)
        now = datetime.now(timezone.utc)

        if existing:
            existing.plan = dto.plan
            existing.status = "active"
            existing.updated_at = now
            return await self._subscription_repo.update(existing)

        subscription = Subscription(
            id=uuid4(),
            user_id=user_id,
            plan=dto.plan,
            status="active",
            current_period_start=now,
            current_period_end=now.replace(year=now.year + 1) if dto.plan != "free" else None,
            created_at=now,
            updated_at=now,
        )
        return await self._subscription_repo.create(subscription)

    async def update_subscription(
        self, user_id: UUID, dto: UpdateSubscriptionDTO
    ) -> Subscription:
        subscription = await self._subscription_repo.get_by_user(user_id)
        if not subscription:
            raise NotFoundError("Subscription")

        if dto.plan is not None:
            subscription.plan = dto.plan
        if dto.cancel_at_period_end is not None:
            subscription.cancel_at_period_end = dto.cancel_at_period_end
        subscription.updated_at = datetime.now(timezone.utc)
        return await self._subscription_repo.update(subscription)

    async def cancel_subscription(self, user_id: UUID) -> Subscription:
        subscription = await self._subscription_repo.get_by_user(user_id)
        if not subscription:
            raise NotFoundError("Subscription")
        subscription.cancel_at_period_end = True
        subscription.updated_at = datetime.now(timezone.utc)
        return await self._subscription_repo.update(subscription)
