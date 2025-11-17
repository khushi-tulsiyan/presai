"""API v1 routes for presentation operations."""

from pathlib import Path
import uuid
from typing import List, Literal, Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pydantic import BaseModel, Field

from app.core.storage import get_storage_dir
from app.schemas import ApplyActionsRequest, PlanEditsRequest, PresentationMetadataResponse
from app.services.llm_service import LLMService, get_llm_service
from app.services.context_service import (
    build_context_payload,
    extract_focus_by_range,
    extract_focus_by_tags,
    store_context,
)
from app.services.slide_service import SlideService


router = APIRouter(prefix="/api/v1/presentation", tags=["presentation"])
slide_service = SlideService()


def _file_path_from_id(file_id: str) -> Path:
    return get_storage_dir() / f"{file_id}.pptx"


def _llm_dependency() -> LLMService:
    try:
        return get_llm_service()
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc


class InitRequest(BaseModel):
    """Placeholder request model for creating a presentation session."""

    topic: str


class FocusRange(BaseModel):
    start: int = Field(..., ge=0)
    end: int = Field(..., ge=0)


class FocusRequest(BaseModel):
    """Request model for extracting a focused context window."""

    file_id: str
    focus_type: Literal["range", "tag"]
    range: Optional[FocusRange] = None
    tags: List[str] = Field(default_factory=list)


class EditRequest(BaseModel):
    """Placeholder request model for editing content."""

    slide_index: int
    changes: dict


class VisualRequest(BaseModel):
    """Placeholder request model for visual adjustments."""

    slide_index: int
    style_hint: str


class PolishRequest(BaseModel):
    """Placeholder request model for final polish actions."""

    slide_index: int
    tone: str


@router.post("/upload")
async def upload_presentation(file: UploadFile = File(...)) -> dict:
    """Persist an uploaded PPTX and return its identifier."""

    if not file.filename or not file.filename.lower().endswith(".pptx"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only .pptx files are supported.")

    storage_dir = get_storage_dir()
    storage_dir.mkdir(parents=True, exist_ok=True)

    file_id = uuid.uuid4().hex
    destination = storage_dir / f"{file_id}.pptx"

    with destination.open("wb") as buffer:
        while chunk := await file.read(1024 * 1024):
            buffer.write(chunk)

    await file.close()

    return {"status": "ok", "file_id": file_id, "path": str(destination)}


@router.get("/metadata/{file_id}", response_model=PresentationMetadataResponse)
async def get_presentation_metadata(file_id: str) -> PresentationMetadataResponse:
    """Return lightweight metadata for the stored presentation."""

    file_path = _file_path_from_id(file_id)
    if not file_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found.")

    slides = slide_service.load_presentation(str(file_path))
    return PresentationMetadataResponse(slides=slides)


@router.post("/apply_actions")
async def apply_presentation_actions(request: ApplyActionsRequest) -> dict:
    """Apply the provided actions to a stored PPTX and persist a new copy."""

    file_path = _file_path_from_id(request.file_id)
    if not file_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found.")

    output_path = get_storage_dir() / f"{request.file_id}_edited.pptx"
    slide_service.apply_actions(str(file_path), request.actions, str(output_path))

    return {
        "status": "ok",
        "file_id": request.file_id,
        "output_path": str(output_path),
    }


@router.post("/plan_edits")
async def plan_edits(
    request: PlanEditsRequest,
    llm_service: LLMService = Depends(_llm_dependency),
) -> dict:
    """Generate slide edit actions using the LLM planner."""

    file_path = _file_path_from_id(request.file_id)
    if not file_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found.")

    slides = slide_service.load_presentation(str(file_path))
    target_indices = set(request.slide_indices)
    selected_slides = [slide for slide in slides if slide.slide_index in target_indices]

    if not selected_slides:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No matching slides for the provided indices.")

    context_payload = build_context_payload(selected_slides)
    summary, actions = await llm_service.plan_slide_actions(
        context_payload,
        request.user_goal,
        request.tone,
        request.constraints,
    )

    return {"status": "ok", "summary": summary, "actions": [action.model_dump() for action in actions]}


@router.post("/init")
async def init_presentation(request: InitRequest) -> dict:
    """Initialize an AI-assisted presentation workspace."""

    # TODO: Kick off LLM reasoning, create initial PPTX outline, etc.
    return {"status": "ok", "endpoint": "init", "request": request.model_dump()}


@router.post("/focus")
async def focus_presentation(request: FocusRequest) -> dict:
    """Select a context window based on range or title tags."""

    file_path = _file_path_from_id(request.file_id)
    if not file_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found.")

    slides = slide_service.load_presentation(str(file_path))

    if request.focus_type == "range":
        if request.range is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Range selection required.")
        focused_slides = extract_focus_by_range(slides, request.range.start, request.range.end)
    else:
        if not request.tags:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Tags are required for tag focus.")
        focused_slides = extract_focus_by_tags(slides, request.tags)

    if not focused_slides:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No slides match the provided focus criteria.")

    text_context = build_context_payload(focused_slides)
    context_id = uuid.uuid4().hex
    store_context(context_id, focused_slides, text_context)

    return {
        "status": "ok",
        "context_id": context_id,
        "slides": [slide.model_dump() for slide in focused_slides],
        "text_context": text_context,
    }


@router.post("/edit")
async def edit_presentation(request: EditRequest) -> dict:
    """Apply a content edit to the presentation."""

    # TODO: Orchestrate LLM suggestions and apply via python-pptx.
    return {"status": "ok", "endpoint": "edit", "request": request.model_dump()}


@router.post("/visual")
async def visual_adjustment(request: VisualRequest) -> dict:
    """Apply visual styling or layout adjustments."""

    # TODO: Implement slide layout and formatting logic.
    return {"status": "ok", "endpoint": "visual", "request": request.model_dump()}


@router.post("/polish")
async def polish_presentation(request: PolishRequest) -> dict:
    """Perform final copy polish and QA steps."""

    # TODO: Run final QA/LLM polish across slides.
    return {"status": "ok", "endpoint": "polish", "request": request.model_dump()}

