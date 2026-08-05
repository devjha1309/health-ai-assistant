import json
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.entities.user import User
from src.domain.interfaces.user_repository import UserRepository
from src.infrastructure.database.models import OAuthAccountModel, UserModel


class SQLAlchemyUserRepository(UserRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    def _to_entity(self, model: UserModel) -> User:
        return User.model_validate(model)

    async def get_by_id(self, user_id: UUID) -> User | None:
        result = await self._session.execute(select(UserModel).where(UserModel.id == user_id))
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None

    async def get_by_email(self, email: str) -> User | None:
        result = await self._session.execute(select(UserModel).where(UserModel.email == email))
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None

    async def create(self, user: User) -> User:
        model = UserModel(
            id=user.id,
            email=user.email,
            hashed_password=user.hashed_password,
            full_name=user.full_name,
            avatar_url=user.avatar_url,
            is_active=user.is_active,
            is_verified=user.is_verified,
            height_cm=user.height_cm,
            weight_kg=user.weight_kg,
            birth_date=user.birth_date,
            gender=user.gender,
            activity_level=user.activity_level,
            daily_calorie_target=user.daily_calorie_target,
            daily_water_target_ml=user.daily_water_target_ml,
            daily_step_target=user.daily_step_target,
            timezone=user.timezone,
        )
        self._session.add(model)
        await self._session.flush()
        await self._session.refresh(model)
        return self._to_entity(model)

    async def update(self, user: User) -> User:
        result = await self._session.execute(select(UserModel).where(UserModel.id == user.id))
        model = result.scalar_one()
        model.email = user.email
        model.hashed_password = user.hashed_password
        model.full_name = user.full_name
        model.avatar_url = user.avatar_url
        model.is_active = user.is_active
        model.is_verified = user.is_verified
        model.height_cm = user.height_cm
        model.weight_kg = user.weight_kg
        model.birth_date = user.birth_date
        model.gender = user.gender
        model.activity_level = user.activity_level
        model.daily_calorie_target = user.daily_calorie_target
        model.daily_water_target_ml = user.daily_water_target_ml
        model.daily_step_target = user.daily_step_target
        model.timezone = user.timezone
        await self._session.flush()
        await self._session.refresh(model)
        return self._to_entity(model)

    async def delete(self, user_id: UUID) -> bool:
        result = await self._session.execute(select(UserModel).where(UserModel.id == user_id))
        model = result.scalar_one_or_none()
        if not model:
            return False
        await self._session.delete(model)
        return True

    async def get_oauth_account(self, provider: str, provider_user_id: str) -> User | None:
        result = await self._session.execute(
            select(OAuthAccountModel).where(
                OAuthAccountModel.provider == provider,
                OAuthAccountModel.provider_user_id == provider_user_id,
            )
        )
        oauth = result.scalar_one_or_none()
        if not oauth:
            return None
        return await self.get_by_id(oauth.user_id)

    async def link_oauth_account(
        self,
        user_id: UUID,
        provider: str,
        provider_user_id: str,
        access_token: str | None = None,
    ) -> None:
        oauth = OAuthAccountModel(
            user_id=user_id,
            provider=provider,
            provider_user_id=provider_user_id,
            access_token=access_token,
        )
        self._session.add(oauth)
        await self._session.flush()
