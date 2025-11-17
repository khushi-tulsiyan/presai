"""Plan models and default plan configurations."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel


class PlanType(str, Enum):
    """Supported plan types for presentation usage."""

    PAY_PER_DECK = "PAY_PER_DECK"
    SUBSCRIPTION = "SUBSCRIPTION"


class PlanConfig(BaseModel):
    """Configuration describing plan limits."""

    name: str
    plan_type: PlanType
    max_decks_per_month: int | None
    max_ai_images_per_deck: int
    max_ai_images_per_month: int | None
    max_tokens_per_call: int


PAY_PER_DECK_PLAN = PlanConfig(
    name="Pay per deck",
    plan_type=PlanType.PAY_PER_DECK,
    max_decks_per_month=1,
    max_ai_images_per_deck=5,
    max_ai_images_per_month=10,
    max_tokens_per_call=2000,
)

SUBSCRIPTION_PLAN = PlanConfig(
    name="Monthly subscription",
    plan_type=PlanType.SUBSCRIPTION,
    max_decks_per_month=20,
    max_ai_images_per_deck=10,
    max_ai_images_per_month=200,
    max_tokens_per_call=4000,
)


