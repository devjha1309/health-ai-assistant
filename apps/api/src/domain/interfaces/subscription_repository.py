from abc import ABC, abstractmethod
from uuid import UUID

from src.domain.entities.subscription import Subscription


class SubscriptionRepository(ABC):
    @abstractmethod
    async def get_by_user(self, user_id: UUID) -> Subscription | None: ...

    @abstractmethod
    async def create(self, subscription: Subscription) -> Subscription: ...

    @abstractmethod
    async def update(self, subscription: Subscription) -> Subscription: ...

    @abstractmethod
    async def get_by_stripe_id(self, stripe_subscription_id: str) -> Subscription | None: ...
