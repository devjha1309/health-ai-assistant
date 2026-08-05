from pydantic import BaseModel


class DietPlanRequestDTO(BaseModel):
    goal: str | None = None
    dietary_restrictions: list[str] = []
    calorie_target: int | None = None
    days: int = 7


class DietPlanDayDTO(BaseModel):
    day: int
    meals: list[dict]
    total_calories: float
    total_protein_g: float
    total_carbs_g: float
    total_fat_g: float


class DietPlanResponseDTO(BaseModel):
    plan_name: str
    days: list[DietPlanDayDTO]
    notes: str | None = None
