"""Helper utilities for validating LLM JSON responses (test-style helper)."""

from __future__ import annotations

from typing import Any, Dict, List

from pydantic import ValidationError

from app.schemas import SlideAction


def is_valid_plan_payload(payload: Dict[str, Any]) -> bool:
    """Return True if payload matches the expected plan schema."""

    if not isinstance(payload, dict):
        return False

    summary = payload.get("summary")
    actions = payload.get("actions")

    if not isinstance(summary, str):
        return False
    if not isinstance(actions, list):
        return False

    for action in actions:
        try:
            SlideAction(**action)
        except ValidationError:
            return False

    return True

