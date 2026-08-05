from pydantic import BaseModel


class SubscribeDTO(BaseModel):
    plan: str


class UpdateSubscriptionDTO(BaseModel):
    plan: str | None = None
    cancel_at_period_end: bool | None = None


PLAN_FEATURES = {
    "free": {
        "name": "Free",
        "price_monthly": 0,
        "features": ["Basic tracking", "Limited chat (10/day)", "Daily summary"],
    },
    "premium": {
        "name": "Premium",
        "price_monthly": 9.99,
        "features": [
            "Unlimited tracking",
            "Unlimited AI coach chat",
            "Personalized diet plans",
            "Weekly health reports",
            "Workout recommendations",
        ],
    },
    "pro": {
        "name": "Pro",
        "price_monthly": 19.99,
        "features": [
            "Everything in Premium",
            "Advanced analytics",
            "Priority support",
            "Custom meal plans",
            "Health report exports",
        ],
    },
}
