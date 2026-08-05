from src.application.dto.diet_dto import DietPlanDayDTO, DietPlanRequestDTO, DietPlanResponseDTO
from src.domain.entities.user import User


def _as_float(value: object, default: float = 0.0) -> float:
    try:
        if value is None:
            return default
        return float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return default


def _normalize_day(raw: dict, index: int) -> DietPlanDayDTO:
    meals = raw.get("meals") if isinstance(raw.get("meals"), list) else []
    normalized_meals: list[dict] = []
    calories = 0.0
    protein = 0.0
    carbs = 0.0
    fat = 0.0

    meal_type_aliases = {
        "breakfast": "breakfast",
        "lunch": "lunch",
        "dinner": "dinner",
        "snack": "snack",
        "snacks": "snack",
    }

    for meal in meals:
        if not isinstance(meal, dict):
            continue
        item = dict(meal)
        macros = item.get("macros") if isinstance(item.get("macros"), dict) else {}

        meal_cal = _as_float(
            item.get("calories") or item.get("total_calories") or macros.get("calories")
        )
        meal_pro = _as_float(
            item.get("protein_g") or item.get("protein") or macros.get("protein")
        )
        meal_carb = _as_float(
            item.get("carbs_g")
            or item.get("carbohydrates")
            or item.get("carbs")
            or macros.get("carbohydrates")
            or macros.get("carbs")
        )
        meal_fat = _as_float(item.get("fat_g") or item.get("fat") or macros.get("fat"))

        raw_type = str(
            item.get("meal_type") or item.get("meal") or item.get("type") or "lunch"
        ).strip().lower()
        meal_type = meal_type_aliases.get(raw_type, "lunch")

        name = (
            item.get("food")
            or item.get("name")
            or item.get("title")
            or item.get("description")
            or f"{meal_type.title()} meal"
        )

        ingredients = item.get("ingredients")
        if not isinstance(ingredients, list) or not ingredients:
            food = str(item.get("food") or item.get("description") or name)
            ingredients = [part.strip() for part in food.replace(" with ", ", ").split(",") if part.strip()]

        instructions = item.get("instructions") or item.get("notes")
        if not instructions and item.get("food"):
            instructions = f"Prepare {item['food']}."

        item.update(
            {
                "name": str(name),
                "meal_type": meal_type,
                "calories": meal_cal,
                "protein_g": meal_pro,
                "carbs_g": meal_carb,
                "fat_g": meal_fat,
                "ingredients": [str(x) for x in ingredients],
                "instructions": str(instructions) if instructions else None,
            }
        )
        normalized_meals.append(item)
        calories += meal_cal
        protein += meal_pro
        carbs += meal_carb
        fat += meal_fat

    day_num = raw.get("day", index + 1)
    try:
        day_num = int(day_num)
    except (TypeError, ValueError):
        day_num = index + 1

    return DietPlanDayDTO(
        day=day_num,
        meals=normalized_meals,
        total_calories=_as_float(raw.get("total_calories"), calories),
        total_protein_g=_as_float(raw.get("total_protein_g"), protein),
        total_carbs_g=_as_float(raw.get("total_carbs_g"), carbs),
        total_fat_g=_as_float(raw.get("total_fat_g"), fat),
    )


def _normalize_plan(result: dict, *, fallback_name: str) -> DietPlanResponseDTO:
    raw_days = result.get("days") if isinstance(result.get("days"), list) else []
    days = [
        _normalize_day(day if isinstance(day, dict) else {}, idx)
        for idx, day in enumerate(raw_days)
    ]
    return DietPlanResponseDTO(
        plan_name=str(result.get("plan_name") or fallback_name),
        days=days,
        notes=result.get("notes"),
    )


class DietUseCases:
    def __init__(self, nutrition_coach_agent: object | None = None) -> None:
        self._nutrition_coach_agent = nutrition_coach_agent

    async def generate_diet_plan(
        self, user: User, dto: DietPlanRequestDTO
    ) -> DietPlanResponseDTO:
        calorie_target = dto.calorie_target or user.daily_calorie_target or 2000
        goal = dto.goal or "balanced nutrition"

        if self._nutrition_coach_agent:
            try:
                result = await self._nutrition_coach_agent.generate_plan(
                    user_id=str(user.id),
                    goal=goal,
                    dietary_restrictions=dto.dietary_restrictions,
                    calorie_target=calorie_target,
                    days=dto.days,
                    user_profile={
                        "weight_kg": user.weight_kg,
                        "height_cm": user.height_cm,
                        "activity_level": user.activity_level,
                        "gender": user.gender,
                    },
                )
                if isinstance(result, dict):
                    return _normalize_plan(result, fallback_name=f"{goal.title()} Plan")
            except Exception:  # noqa: BLE001
                pass

        # Deterministic fallback so the Diet page always works.
        sample_meals = [
            {
                "name": "Greek Yogurt Bowl",
                "meal_type": "breakfast",
                "calories": round(calorie_target * 0.25),
                "protein_g": 25,
                "carbs_g": 35,
                "fat_g": 8,
                "ingredients": ["Greek yogurt", "berries", "honey", "granola"],
                "instructions": "Top yogurt with berries, honey, and granola.",
            },
            {
                "name": "Grilled Chicken Salad",
                "meal_type": "lunch",
                "calories": round(calorie_target * 0.35),
                "protein_g": 40,
                "carbs_g": 30,
                "fat_g": 15,
                "ingredients": ["chicken breast", "mixed greens", "olive oil", "quinoa"],
                "instructions": "Grill chicken and toss with greens, quinoa, and olive oil.",
            },
            {
                "name": "Salmon with Veggies",
                "meal_type": "dinner",
                "calories": round(calorie_target * 0.30),
                "protein_g": 35,
                "carbs_g": 25,
                "fat_g": 18,
                "ingredients": ["salmon", "broccoli", "sweet potato"],
                "instructions": "Bake salmon and serve with roasted veggies.",
            },
            {
                "name": "Apple & Almonds",
                "meal_type": "snack",
                "calories": round(calorie_target * 0.10),
                "protein_g": 6,
                "carbs_g": 18,
                "fat_g": 9,
                "ingredients": ["apple", "almonds"],
                "instructions": "Pair a medium apple with a small handful of almonds.",
            },
        ]
        days = [
            DietPlanDayDTO(
                day=i + 1,
                meals=sample_meals,
                total_calories=float(sum(m["calories"] for m in sample_meals)),
                total_protein_g=float(sum(m["protein_g"] for m in sample_meals)),
                total_carbs_g=float(sum(m["carbs_g"] for m in sample_meals)),
                total_fat_g=float(sum(m["fat_g"] for m in sample_meals)),
            )
            for i in range(max(dto.days, 1))
        ]
        return DietPlanResponseDTO(
            plan_name=f"{goal.title()} Plan",
            days=days,
            notes="Balanced starter plan. Regenerate anytime for a fresh AI variation.",
        )
