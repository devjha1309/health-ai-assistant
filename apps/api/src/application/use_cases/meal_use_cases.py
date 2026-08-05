from datetime import datetime, timezone
from uuid import UUID, uuid4

from src.application.dto.meal_dto import CreateMealDTO, MealItemDTO, UpdateMealDTO, VoiceLogMealDTO
from src.core.exceptions import NotFoundError
from src.domain.entities.meal import Meal, MealItem
from src.domain.interfaces.llm_provider import LLMProvider
from src.domain.interfaces.meal_repository import MealRepository

_MEAL_PARSE_SCHEMA = {
    "name": "string",
    "confidence": "number between 0 and 1",
    "notes": "string or null",
    "total_calories": "number",
    "total_protein_g": "number",
    "total_carbs_g": "number",
    "total_fat_g": "number",
    "items": [
        {
            "name": "string",
            "quantity": "number",
            "unit": "string",
            "calories": "number",
            "protein_g": "number",
            "carbs_g": "number",
            "fat_g": "number",
        }
    ],
}


class MealUseCases:
    def __init__(self, meal_repo: MealRepository, llm_provider: LLMProvider | None = None) -> None:
        self._meal_repo = meal_repo
        self._llm_provider = llm_provider

    async def list_meals(
        self,
        user_id: UUID,
        start: datetime | None = None,
        end: datetime | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Meal]:
        return await self._meal_repo.list_by_user(user_id, start, end, limit, offset)

    async def get_meal(self, meal_id: UUID, user_id: UUID) -> Meal:
        meal = await self._meal_repo.get_by_id(meal_id)
        if not meal or meal.user_id != user_id:
            raise NotFoundError("Meal", str(meal_id))
        return meal

    async def create_meal(self, user_id: UUID, dto: CreateMealDTO) -> Meal:
        now = datetime.now(timezone.utc)
        logged_at = dto.logged_at or now
        items = self._build_items(dto.items, now)
        totals = self._calculate_totals(items)

        meal = Meal(
            id=uuid4(),
            user_id=user_id,
            name=dto.name,
            meal_type=dto.meal_type,
            notes=dto.notes,
            total_calories=totals["calories"],
            total_protein_g=totals["protein"],
            total_carbs_g=totals["carbs"],
            total_fat_g=totals["fat"],
            logged_at=logged_at,
            created_at=now,
            updated_at=now,
        )
        return await self._meal_repo.create(meal, items)

    async def update_meal(self, meal_id: UUID, user_id: UUID, dto: UpdateMealDTO) -> Meal:
        meal = await self.get_meal(meal_id, user_id)
        if dto.name is not None:
            meal.name = dto.name
        if dto.meal_type is not None:
            meal.meal_type = dto.meal_type
        if dto.notes is not None:
            meal.notes = dto.notes
        if dto.logged_at is not None:
            meal.logged_at = dto.logged_at
        meal.updated_at = datetime.now(timezone.utc)
        return await self._meal_repo.update(meal)

    async def delete_meal(self, meal_id: UUID, user_id: UUID) -> bool:
        await self.get_meal(meal_id, user_id)
        return await self._meal_repo.delete(meal_id)

    async def lookup_barcode(self, barcode: str) -> dict | None:
        return await self._meal_repo.get_food_by_barcode(barcode)

    async def recognize_from_description(self, description: str) -> dict:
        if not self._llm_provider:
            raise NotFoundError("LLM provider")

        result = await self._llm_provider.structured_output(
            f"Parse this meal description into structured nutrition data: {description}",
            _MEAL_PARSE_SCHEMA,
            system=(
                "You are a nutrition expert. Extract meal items and estimate nutrition. "
                "Every item MUST include realistic non-zero calories, protein_g, carbs_g, and fat_g. "
                "Respond with valid JSON only."
            ),
        )
        return self._normalize_recognition(result, fallback_name="Recognized meal")

    async def recognize_from_image(
        self,
        *,
        image_bytes: bytes,
        content_type: str,
        hint: str | None = None,
    ) -> dict:
        if not self._llm_provider:
            raise NotFoundError("LLM provider")

        import base64

        mime = content_type or "image/jpeg"
        if mime == "image/jpg":
            mime = "image/jpeg"
        data_url = f"data:{mime};base64,{base64.b64encode(image_bytes).decode('ascii')}"
        prompt = (
            "Identify the foods in this meal photo and estimate portions, calories, and macros."
        )
        if hint:
            prompt += f" Additional context from the user: {hint}"

        result = await self._llm_provider.structured_output_with_image(
            prompt,
            _MEAL_PARSE_SCHEMA,
            image_data_url=data_url,
            system=(
                "You are a nutrition expert analyzing a meal photo. "
                "Identify visible foods and estimate nutrition conservatively. "
                "Every item MUST include realistic non-zero calories, protein_g, carbs_g, and fat_g. "
                "Also include total_calories, total_protein_g, total_carbs_g, total_fat_g. "
                "Respond with valid JSON only."
            ),
        )
        recognition = self._normalize_recognition(result, fallback_name="Meal from photo")
        if recognition["calories"] <= 0 and recognition["name"] == "Meal from photo":
            raise ValueError("Could not identify foods in this image. Try a clearer photo.")
        return recognition

    async def voice_log_meal(self, user_id: UUID, dto: VoiceLogMealDTO) -> Meal:
        recognition = await self.recognize_from_description(dto.transcript)
        items = [
            MealItemDTO(
                name=item,
                quantity=1.0,
                unit="serving",
                calories=recognition["calories"] / max(len(recognition["items"]), 1),
                protein_g=recognition["protein_g"] / max(len(recognition["items"]), 1),
                carbs_g=recognition["carbs_g"] / max(len(recognition["items"]), 1),
                fat_g=recognition["fat_g"] / max(len(recognition["items"]), 1),
            )
            for item in recognition["items"]
        ]
        if not items:
            items = [
                MealItemDTO(
                    name=recognition["name"],
                    calories=recognition["calories"],
                    protein_g=recognition["protein_g"],
                    carbs_g=recognition["carbs_g"],
                    fat_g=recognition["fat_g"],
                )
            ]

        # Prefer detailed items from raw parse when available
        raw_items = recognition.get("_raw_items") or []
        if raw_items:
            items = [
                MealItemDTO(
                    name=str(item.get("name", "Food")),
                    quantity=float(item.get("quantity", 1.0) or 1.0),
                    unit=str(item.get("unit", "serving") or "serving"),
                    calories=float(item.get("calories", 0) or 0),
                    protein_g=float(item.get("protein_g", 0) or 0),
                    carbs_g=float(item.get("carbs_g", 0) or 0),
                    fat_g=float(item.get("fat_g", 0) or 0),
                )
                for item in raw_items
                if isinstance(item, dict) and item.get("name")
            ]

        create_dto = CreateMealDTO(
            name=recognition["name"],
            meal_type=dto.meal_type,
            notes=recognition.get("notes"),
            items=items,
        )
        return await self.create_meal(user_id, create_dto)

    def _normalize_recognition(self, result: dict, *, fallback_name: str) -> dict:
        if not isinstance(result, dict):
            result = {}
        # Recover JSON embedded in a raw text fallback payload.
        if "raw" in result and len(result) <= 2:
            import json
            import re

            raw = str(result.get("raw") or "")
            match = re.search(r"\{.*\}", raw, flags=re.DOTALL)
            if match:
                try:
                    result = json.loads(match.group(0))
                except json.JSONDecodeError:
                    pass

        raw_items = result.get("items") if isinstance(result.get("items"), list) else []
        item_names: list[str] = []
        calories = 0.0
        protein = 0.0
        carbs = 0.0
        fat = 0.0
        structured_items: list[dict] = []

        for item in raw_items:
            if isinstance(item, str):
                name = item.strip()
                if name:
                    item_names.append(name)
                continue
            if not isinstance(item, dict):
                continue
            name = str(item.get("name") or "").strip()
            if not name:
                continue
            item_names.append(name)
            item_cal = float(item.get("calories", 0) or 0)
            item_pro = float(item.get("protein_g", 0) or 0)
            item_carb = float(item.get("carbs_g", 0) or 0)
            item_fat = float(item.get("fat_g", 0) or 0)
            calories += item_cal
            protein += item_pro
            carbs += item_carb
            fat += item_fat
            structured_items.append(
                {
                    "name": name,
                    "quantity": float(item.get("quantity", 1.0) or 1.0),
                    "unit": str(item.get("unit", "serving") or "serving"),
                    "calories": item_cal,
                    "protein_g": item_pro,
                    "carbs_g": item_carb,
                    "fat_g": item_fat,
                }
            )

        total_calories = float(result.get("total_calories") or result.get("calories") or 0)
        total_protein = float(result.get("total_protein_g") or result.get("protein_g") or 0)
        total_carbs = float(result.get("total_carbs_g") or result.get("carbs_g") or 0)
        total_fat = float(result.get("total_fat_g") or result.get("fat_g") or 0)

        if calories <= 0 and total_calories > 0:
            calories = total_calories
        if protein <= 0 and total_protein > 0:
            protein = total_protein
        if carbs <= 0 and total_carbs > 0:
            carbs = total_carbs
        if fat <= 0 and total_fat > 0:
            fat = total_fat

        # Prefer explicit totals when they look more complete than item sums.
        if total_calories > calories:
            calories = total_calories
        if total_protein > protein:
            protein = total_protein
        if total_carbs > carbs:
            carbs = total_carbs
        if total_fat > fat:
            fat = total_fat

        name = str(result.get("name") or "").strip() or (
            ", ".join(item_names[:3]) if item_names else fallback_name
        )
        try:
            confidence = float(result.get("confidence", 0.75) or 0.75)
        except (TypeError, ValueError):
            confidence = 0.75
        confidence = max(0.0, min(1.0, confidence))

        if not structured_items and item_names:
            share = max(len(item_names), 1)
            structured_items = [
                {
                    "name": item_name,
                    "quantity": 1.0,
                    "unit": "serving",
                    "calories": round(calories / share, 1),
                    "protein_g": round(protein / share, 1),
                    "carbs_g": round(carbs / share, 1),
                    "fat_g": round(fat / share, 1),
                }
                for item_name in item_names
            ]

        return {
            "name": name,
            "calories": calories,
            "protein_g": protein,
            "carbs_g": carbs,
            "fat_g": fat,
            "confidence": confidence,
            "items": item_names or [name],
            "notes": result.get("notes"),
            "_raw_items": structured_items,
        }

    def _build_items(self, item_dtos: list[MealItemDTO], now: datetime) -> list[MealItem]:
        return [
            MealItem(
                id=uuid4(),
                meal_id=uuid4(),
                name=item.name,
                quantity=item.quantity,
                unit=item.unit,
                calories=item.calories,
                protein_g=item.protein_g,
                carbs_g=item.carbs_g,
                fat_g=item.fat_g,
                fiber_g=item.fiber_g,
                barcode=item.barcode,
                created_at=now,
            )
            for item in item_dtos
        ]

    def _calculate_totals(self, items: list[MealItem]) -> dict[str, float]:
        return {
            "calories": sum(i.calories for i in items),
            "protein": sum(i.protein_g for i in items),
            "carbs": sum(i.carbs_g for i in items),
            "fat": sum(i.fat_g for i in items),
        }
