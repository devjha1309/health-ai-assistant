from pydantic import BaseModel


class DietPlanRequest(BaseModel):
    goal: str | None = None
    dietary_restrictions: list[str] = []
    calorie_target: int | None = None
    days: int = 7


class DietPlanDaySchema(BaseModel):
    day: int
    meals: list[dict]
    total_calories: float
    total_protein_g: float
    total_carbs_g: float
    total_fat_g: float


class DietPlanResponse(BaseModel):
    plan_name: str
    days: list[DietPlanDaySchema]
    notes: str | None = None
