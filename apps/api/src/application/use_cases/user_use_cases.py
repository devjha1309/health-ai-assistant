from datetime import datetime, timezone
from uuid import UUID

from src.core.exceptions import NotFoundError
from src.domain.entities.user import User
from src.domain.interfaces.user_repository import UserRepository


class UserUseCases:
    def __init__(self, user_repo: UserRepository) -> None:
        self._user_repo = user_repo

    async def get_profile(self, user_id: UUID) -> User:
        user = await self._user_repo.get_by_id(user_id)
        if not user:
            raise NotFoundError("User", str(user_id))
        return user

    async def update_profile(self, user_id: UUID, updates: dict) -> User:
        user = await self.get_profile(user_id)
        allowed_fields = {
            "full_name", "avatar_url", "height_cm", "weight_kg", "birth_date",
            "gender", "activity_level", "daily_calorie_target",
            "daily_water_target_ml", "daily_step_target", "timezone",
        }
        for field, value in updates.items():
            if field in allowed_fields and value is not None:
                setattr(user, field, value)
        user.updated_at = datetime.now(timezone.utc)
        return await self._user_repo.update(user)

    async def delete_account(self, user_id: UUID) -> bool:
        return await self._user_repo.delete(user_id)
