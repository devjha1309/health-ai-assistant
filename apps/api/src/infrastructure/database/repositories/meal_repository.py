import json
from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.domain.entities.meal import Meal, MealItem
from src.domain.interfaces.meal_repository import MealRepository
from src.infrastructure.database.models import FoodBarcodeModel, MealItemModel, MealModel


class SQLAlchemyMealRepository(MealRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    def _item_to_entity(self, model: MealItemModel) -> MealItem:
        return MealItem.model_validate(model)

    def _to_entity(self, model: MealModel) -> Meal:
        meal = Meal.model_validate(model)
        meal.items = [self._item_to_entity(i) for i in model.items]
        return meal

    async def get_by_id(self, meal_id: UUID) -> Meal | None:
        result = await self._session.execute(
            select(MealModel)
            .options(selectinload(MealModel.items))
            .where(MealModel.id == meal_id)
        )
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None

    async def list_by_user(
        self,
        user_id: UUID,
        start: datetime | None = None,
        end: datetime | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Meal]:
        query = (
            select(MealModel)
            .options(selectinload(MealModel.items))
            .where(MealModel.user_id == user_id)
            .order_by(MealModel.logged_at.desc())
            .limit(limit)
            .offset(offset)
        )
        if start:
            query = query.where(MealModel.logged_at >= start)
        if end:
            query = query.where(MealModel.logged_at <= end)
        result = await self._session.execute(query)
        return [self._to_entity(m) for m in result.scalars().all()]

    async def create(self, meal: Meal, items: list[MealItem]) -> Meal:
        model = MealModel(
            id=meal.id,
            user_id=meal.user_id,
            name=meal.name,
            meal_type=meal.meal_type,
            notes=meal.notes,
            total_calories=meal.total_calories,
            total_protein_g=meal.total_protein_g,
            total_carbs_g=meal.total_carbs_g,
            total_fat_g=meal.total_fat_g,
            logged_at=meal.logged_at,
        )
        for item in items:
            model.items.append(
                MealItemModel(
                    id=item.id,
                    meal_id=meal.id,
                    name=item.name,
                    quantity=item.quantity,
                    unit=item.unit,
                    calories=item.calories,
                    protein_g=item.protein_g,
                    carbs_g=item.carbs_g,
                    fat_g=item.fat_g,
                    fiber_g=item.fiber_g,
                    barcode=item.barcode,
                    created_at=item.created_at,
                )
            )
        self._session.add(model)
        await self._session.flush()
        await self._session.refresh(model, ["items"])
        return self._to_entity(model)

    async def update(self, meal: Meal) -> Meal:
        result = await self._session.execute(
            select(MealModel)
            .options(selectinload(MealModel.items))
            .where(MealModel.id == meal.id)
        )
        model = result.scalar_one()
        model.name = meal.name
        model.meal_type = meal.meal_type
        model.notes = meal.notes
        model.total_calories = meal.total_calories
        model.total_protein_g = meal.total_protein_g
        model.total_carbs_g = meal.total_carbs_g
        model.total_fat_g = meal.total_fat_g
        model.logged_at = meal.logged_at
        await self._session.flush()
        await self._session.refresh(model, ["items"])
        return self._to_entity(model)

    async def delete(self, meal_id: UUID) -> bool:
        result = await self._session.execute(select(MealModel).where(MealModel.id == meal_id))
        model = result.scalar_one_or_none()
        if not model:
            return False
        await self._session.delete(model)
        return True

    async def get_food_by_barcode(self, barcode: str) -> dict | None:
        result = await self._session.execute(
            select(FoodBarcodeModel).where(FoodBarcodeModel.barcode == barcode)
        )
        model = result.scalar_one_or_none()
        if not model:
            return None
        data = {
            "barcode": model.barcode,
            "name": model.name,
            "brand": model.brand,
            "calories_per_100g": model.calories_per_100g,
            "protein_g": model.protein_g,
            "carbs_g": model.carbs_g,
            "fat_g": model.fat_g,
            "fiber_g": model.fiber_g,
            "serving_size_g": model.serving_size_g,
        }
        if model.data_json:
            data.update(json.loads(model.data_json))
        return data

    async def upsert_food_barcode(self, barcode: str, data: dict) -> dict:
        result = await self._session.execute(
            select(FoodBarcodeModel).where(FoodBarcodeModel.barcode == barcode)
        )
        model = result.scalar_one_or_none()
        if model:
            model.name = data.get("name", model.name)
            model.brand = data.get("brand", model.brand)
            model.calories_per_100g = data.get("calories_per_100g", model.calories_per_100g)
            model.protein_g = data.get("protein_g", model.protein_g)
            model.carbs_g = data.get("carbs_g", model.carbs_g)
            model.fat_g = data.get("fat_g", model.fat_g)
            model.fiber_g = data.get("fiber_g", model.fiber_g)
            model.serving_size_g = data.get("serving_size_g", model.serving_size_g)
            model.data_json = json.dumps(data)
        else:
            model = FoodBarcodeModel(
                barcode=barcode,
                name=data.get("name", "Unknown"),
                brand=data.get("brand"),
                calories_per_100g=data.get("calories_per_100g"),
                protein_g=data.get("protein_g"),
                carbs_g=data.get("carbs_g"),
                fat_g=data.get("fat_g"),
                fiber_g=data.get("fiber_g"),
                serving_size_g=data.get("serving_size_g"),
                data_json=json.dumps(data),
            )
            self._session.add(model)
        await self._session.flush()
        return await self.get_food_by_barcode(barcode) or {}
