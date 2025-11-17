"""Pydantic schemas for presentation metadata and action requests."""

from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class SlideMetadata(BaseModel):
    """Basic representation of slide text content."""

    slide_index: int = Field(..., ge=0)
    title: str = ""
    body: str = ""
    notes: str = ""


class PresentationMetadataResponse(BaseModel):
    """Response returned when exposing slide metadata."""

    slides: List[SlideMetadata]


class ActionOperation(BaseModel):
    """Single transformation instruction for a slide component."""

    op: Literal[
        "replace_text",
        "simplify_text",
        "summarise_bullets",
        "add_note",
        "add_image_suggestion",
        "add_chart_suggestion",
        "fix_grammar",
        "align_headings",
    ]
    target: Literal["title", "body", "notes", "all"]
    text: Optional[str] = None
    extra: Optional[Dict[str, Any]] = None


class SlideAction(BaseModel):
    """A collection of operations applied to a single slide."""

    slide_index: int = Field(..., ge=0)
    operations: List[ActionOperation]


class ApplyActionsRequest(BaseModel):
    """Request payload for mutating a stored presentation."""

    file_id: str
    actions: List[SlideAction]
    user_id: Optional[str] = None
    plan_type: Optional[str] = None


class PlanEditsRequest(BaseModel):
    """Request payload for generating slide edit plans via LLM."""

    file_id: str
    slide_indices: List[int] = Field(..., min_items=1)
    user_goal: str
    tone: str
    constraints: List[str] = Field(default_factory=list)
    user_id: Optional[str] = None
    plan_type: Optional[str] = None

