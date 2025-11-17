"""Utilities for building contextual slide windows for the agent."""

from __future__ import annotations

from typing import Dict, List, Optional

from app.schemas import SlideMetadata

ContextPayload = Dict[str, object]
_CONTEXT_STORE: Dict[str, ContextPayload] = {}


def extract_focus_by_range(slides: List[SlideMetadata], start: int, end: int) -> List[SlideMetadata]:
    """Return slides between the provided indices (inclusive)."""

    if not slides:
        return []

    start_idx = max(0, start)
    end_idx = min(len(slides) - 1, end)

    return [slide for slide in slides if start_idx <= slide.slide_index <= end_idx]


def extract_focus_by_tags(slides: List[SlideMetadata], tags: List[str]) -> List[SlideMetadata]:
    """Return slides whose titles include any of the requested tags (case-insensitive)."""

    if not tags:
        return []

    lowered = [tag.lower() for tag in tags if tag]
    if not lowered:
        return []

    focused: List[SlideMetadata] = []
    for slide in slides:
        title = (slide.title or "").lower()
        if any(tag in title for tag in lowered):
            focused.append(slide)

    return focused


def build_context_payload(slides: List[SlideMetadata]) -> str:
    """Create a textual summary of selected slides suitable for LLM context windows."""

    snippets: List[str] = []
    for slide in slides:
        pieces = [
            f"Slide {slide.slide_index + 1}",
            slide.title or "",
            slide.body or "",
            slide.notes or "",
        ]
        snippet = " — ".join(filter(None, (piece.strip() for piece in pieces)))
        if snippet:
            snippets.append(snippet)
    return "\n".join(snippets)


def store_context(context_id: str, slides: List[SlideMetadata], text_context: str) -> None:
    """Persist context payload in-memory for quick retrieval."""

    _CONTEXT_STORE[context_id] = {
        "slides": slides,
        "text_context": text_context,
    }


def get_context(context_id: str) -> Optional[ContextPayload]:
    """Fetch a previously stored context payload."""

    return _CONTEXT_STORE.get(context_id)

