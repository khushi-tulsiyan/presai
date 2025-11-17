"""Simple usage tracking service with JSON-backed persistence."""

from __future__ import annotations

import json
import os
from pathlib import Path
from threading import Lock
from typing import Any, Dict, Tuple

from app.core.storage import ensure_storage_dir
from app.models.plans import PAY_PER_DECK_PLAN, SUBSCRIPTION_PLAN, PlanConfig, PlanType


def _plan_config_from_type(plan_type: PlanType) -> PlanConfig:
    if plan_type == PlanType.SUBSCRIPTION:
        return SUBSCRIPTION_PLAN
    return PAY_PER_DECK_PLAN


def _current_period_key() -> str:
    """Return year-month key to bucket monthly usage."""

    from datetime import datetime

    return datetime.utcnow().strftime("%Y-%m")


def _parse_plan_overrides(env_value: str | None) -> Dict[str, PlanType]:
    overrides: Dict[str, PlanType] = {}
    if not env_value:
        return overrides

    for token in env_value.split(","):
        token = token.strip()
        if not token:
            continue
        overrides[token] = PlanType.SUBSCRIPTION
    return overrides


class UsageService:
    """In-memory helper backed by a JSON file in storage/usage.json."""

    def __init__(self, storage_dir: Path | None = None) -> None:
        self._storage_dir = storage_dir or ensure_storage_dir()
        self._usage_file = self._storage_dir / "usage.json"
        self._lock = Lock()
        default_plan_value = os.getenv("DEFAULT_PLAN_TYPE", PlanType.PAY_PER_DECK.value)
        try:
            self._default_plan = PlanType(default_plan_value)
        except ValueError:
            self._default_plan = PlanType.PAY_PER_DECK
        self._plan_overrides = _parse_plan_overrides(os.getenv("SUBSCRIPTION_USER_IDS"))
        self._ensure_file()

    def _ensure_file(self) -> None:
        if not self._usage_file.exists():
            self._usage_file.write_text("{}", encoding="utf-8")

    def _load(self) -> Dict[str, Any]:
        try:
            return json.loads(self._usage_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return {}

    def _save(self, data: Dict[str, Any]) -> None:
        self._usage_file.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def _resolve_plan_type(self, user_id: str) -> PlanType:
        if user_id in self._plan_overrides:
            return self._plan_overrides[user_id]
        return self._default_plan

    def _get_or_create_entry(self, data: Dict[str, Any], user_id: str) -> Tuple[Dict[str, Any], bool]:
        created = False
        if user_id not in data:
            data[user_id] = {
                "plan_type": self._resolve_plan_type(user_id).value,
                "period": _current_period_key(),
                "usage": {"decks_this_month": 0, "images_this_month": 0},
            }
            created = True

        entry = data[user_id]
        period = entry.get("period")
        current_period = _current_period_key()
        if period != current_period:
            entry["period"] = current_period
            entry["usage"] = {"decks_this_month": 0, "images_this_month": 0}
        return entry, created

    def get_user_plan(self, user_id: str) -> PlanConfig:
        """Return the user's plan (creates record if needed)."""

        with self._lock:
            data = self._load()
            entry, created = self._get_or_create_entry(data, user_id)
            if created:
                self._save(data)
            return _plan_config_from_type(PlanType(entry["plan_type"]))

    def set_user_plan(self, user_id: str, plan_type: PlanType) -> None:
        """Explicitly set a user's plan (useful for tests/admin)."""

        with self._lock:
            data = self._load()
            entry, _ = self._get_or_create_entry(data, user_id)
            entry["plan_type"] = plan_type.value
            data[user_id] = entry
            self._save(data)

    def increment_deck_usage(self, user_id: str) -> None:
        with self._lock:
            data = self._load()
            entry, _ = self._get_or_create_entry(data, user_id)
            entry.setdefault("usage", {})
            entry["usage"]["decks_this_month"] = entry["usage"].get("decks_this_month", 0) + 1
            data[user_id] = entry
            self._save(data)

    def increment_image_usage(self, user_id: str, count: int) -> None:
        if count <= 0:
            return
        with self._lock:
            data = self._load()
            entry, _ = self._get_or_create_entry(data, user_id)
            entry.setdefault("usage", {})
            entry["usage"]["images_this_month"] = entry["usage"].get("images_this_month", 0) + count
            data[user_id] = entry
            self._save(data)

    def get_usage_summary(self, user_id: str) -> Dict[str, Any]:
        with self._lock:
            data = self._load()
            entry, created = self._get_or_create_entry(data, user_id)
            if created:
                self._save(data)
            usage = entry.get("usage", {})
            return {
                "period": entry.get("period"),
                "plan_type": entry.get("plan_type"),
                "decks_this_month": usage.get("decks_this_month", 0),
                "images_this_month": usage.get("images_this_month", 0),
            }


_USAGE_SERVICE: UsageService | None = None


def get_usage_service() -> UsageService:
    global _USAGE_SERVICE
    if _USAGE_SERVICE is None:
        _USAGE_SERVICE = UsageService()
    return _USAGE_SERVICE


