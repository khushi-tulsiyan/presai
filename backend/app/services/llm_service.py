"""Service for interacting with an OpenAI-compatible endpoint."""

from __future__ import annotations

import json
import logging
from copy import deepcopy
from typing import Any, Dict, List, Optional, Tuple

import httpx
from pydantic import ValidationError

from app.core.config import get_settings
from app.schemas import SlideAction, SlideMetadata
from app.services.context_service import build_context_payload

logger = logging.getLogger(__name__)


SCHEMA_INSTRUCTIONS = """
Return ONLY JSON (no markdown fences or prose). The JSON must match:
{
  "summary": "short description",
  "actions": [
    {
      "slide_index": <int>,
      "operations": [
        {
          "op": "replace_text|simplify_text|summarise_bullets|add_note|add_image_suggestion|add_chart_suggestion|fix_grammar|align_headings",
          "target": "title|body|notes|all",
          "text": "optional string",
          "extra": { "optional": "metadata" }
        }
      ]
    }
  ]
}
""".strip()

ALLOWED_OPS = {
    "replace_text",
    "simplify_text",
    "summarise_bullets",
    "add_note",
    "add_image_suggestion",
    "add_chart_suggestion",
    "fix_grammar",
    "align_headings",
}


class LLMService:
    """Encapsulates LLM-powered planning logic."""

    def __init__(self, api_key: str, api_base: Optional[str] = None, model_name: Optional[str] = None) -> None:
        if not api_key:
            raise ValueError("OPENAI_API_KEY is not configured.")

        self.api_key = api_key
        self.api_base = (api_base or "https://api.openai.com/v1").rstrip("/")
        self.model_name = model_name or "gpt-4o-mini"
        self._client = httpx.AsyncClient(
            base_url=self.api_base,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            timeout=45.0,
        )

    async def plan_edits(
        self,
        slides: List[SlideMetadata],
        user_goal: str,
        tone: str,
        constraints: List[str],
    ) -> Tuple[str, List[SlideAction]]:
        """Call the LLM to generate structured edit plans with summary."""

        context = build_context_payload(slides)
        # TODO: Extend context builder to include visual cues once visuals stage lands.
        return await self.plan_slide_actions(context, user_goal, tone, constraints)

    async def plan_slide_actions(
        self,
        context: str,
        user_goal: str,
        tone: str,
        constraints: List[str],
    ) -> Tuple[str, List[SlideAction]]:
        """Produce summary + actions for a given context window."""

        user_prompt = self._build_prompt(context, user_goal, tone, constraints)
        base_messages = [
            {
                "role": "system",
                "content": (
                    "You are an AI presentation editor. "
                    "Respond ONLY with valid JSON adhering to the provided schema."
                ),
            },
            {"role": "user", "content": user_prompt},
        ]

        primary_response = await self._invoke_chat(base_messages)
        summary, actions = self._parse_plan(primary_response)

        if summary is None:
            repair_messages = deepcopy(base_messages)
            repair_messages.append({"role": "assistant", "content": primary_response or ""})
            repair_messages.append(
                {
                    "role": "user",
                    "content": (
                        "Your previous reply was invalid. Output ONLY the JSON object described earlier. "
                        "No prose, no explanation."
                    ),
                }
            )
            repaired_response = await self._invoke_chat(repair_messages)
            summary, actions = self._parse_plan(repaired_response)

        if summary is None:
            return "", []

        # TODO: Add polish-stage planning variations once copy editing workflows are defined.
        return summary, actions

    async def _invoke_chat(self, messages: List[Dict[str, str]]) -> Optional[str]:
        payload = {
            "model": self.model_name,
            "messages": messages,
            "temperature": 0.2,
        }
        try:
            response = await self._client.post("/chat/completions", json=payload)
            response.raise_for_status()
        except httpx.HTTPError as exc:
            logger.error("LLM request failed: %s", exc)
            return None

        return self._extract_content(response)

    def _build_prompt(
        self,
        context: str,
        user_goal: str,
        tone: str,
        constraints: List[str],
    ) -> str:
        constraints_text = "\n".join(f"- {item}" for item in constraints) if constraints else "None provided."
        return (
            "Context window:\n"
            f"{context}\n\n"
            f"User goal: {user_goal}\n"
            f"Tone: {tone}\n"
            f"Constraints:\n{constraints_text}\n\n"
            f"{SCHEMA_INSTRUCTIONS}"
        )

    def _extract_content(self, response: httpx.Response) -> Optional[str]:
        try:
            data = response.json()
            return data["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError):
            logger.error("Unexpected LLM response format: %s", response.text)
            return None

    def _parse_plan(self, content: Optional[str]) -> Tuple[Optional[str], Optional[List[SlideAction]]]:
        """Parse and validate JSON returned by the model."""

        if not content:
            return None, None

        cleaned = self._strip_code_fences(content)

        try:
            payload = json.loads(cleaned)
        except json.JSONDecodeError:
            logger.warning("Failed to parse LLM JSON output")
            return None, None

        if not self._validate_plan_schema(payload):
            return None, None

        summary = payload.get("summary", "") or ""
        actions_data = payload.get("actions", [])

        parsed: List[SlideAction] = []
        for item in actions_data:
            try:
                parsed.append(SlideAction(**item))
            except ValidationError as exc:
                logger.warning("Dropping invalid action payload: %s", exc)

        return summary, parsed

    def _strip_code_fences(self, text: str) -> str:
        text = text.strip()
        if "```" not in text:
            return text

        segments = text.split("```")
        for segment in segments:
            candidate = segment.strip()
            if candidate.startswith("{") or candidate.startswith("["):
                return candidate
        return text

    def _validate_plan_schema(self, payload: Any) -> bool:
        if not isinstance(payload, dict):
            return False

        summary = payload.get("summary")
        actions = payload.get("actions")
        if not isinstance(summary, str):
            return False
        if not isinstance(actions, list) or not actions:
            return False

        for action in actions:
            if not isinstance(action, dict):
                return False
            if not isinstance(action.get("slide_index"), int):
                return False
            operations = action.get("operations")
            if not isinstance(operations, list) or not operations:
                return False
            for op in operations:
                if not isinstance(op, dict):
                    return False
                if op.get("op") not in ALLOWED_OPS:
                    return False
                if op.get("target") not in {"title", "body", "notes", "all"}:
                    return False
                if "text" in op and op["text"] is not None and not isinstance(op["text"], str):
                    return False
                if "extra" in op and op["extra"] is not None and not isinstance(op["extra"], dict):
                    return False
        return True


_llm_service: Optional[LLMService] = None


def get_llm_service() -> LLMService:
    """Return a singleton LLMService instance configured from env vars."""

    global _llm_service
    if _llm_service is None:
        settings = get_settings()
        _llm_service = LLMService(
            api_key=settings.openai_api_key,
            api_base=settings.openai_api_base,
            model_name=settings.openai_model_name,
        )
    return _llm_service

