"""PPTX slide manipulation service built on python-pptx."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable, List, Optional

from pptx import Presentation  # type: ignore
from pptx.slide import Slide  # type: ignore
from pptx.shapes.base import BaseShape  # type: ignore

from app.schemas import ActionOperation, SlideAction, SlideMetadata


class SlideService:
    """Wrap python-pptx functionality for presentation editing."""

    def load_presentation(self, file_path: str) -> List[SlideMetadata]:
        """Return lightweight metadata describing each slide in the deck."""

        presentation = Presentation(file_path)
        metadata: List[SlideMetadata] = []

        for idx, slide in enumerate(presentation.slides):
            title, bodies = self._extract_title_body(slide)
            notes = self._extract_notes(slide)
            metadata.append(
                SlideMetadata(
                    slide_index=idx,
                    title=title,
                    body="\n".join(filter(None, bodies)),
                    notes=notes,
                )
            )

        return metadata

    def apply_actions(self, file_path: str, actions: List[SlideAction], output_path: str) -> None:
        """Apply the requested actions to the slide deck and persist the file."""

        presentation = Presentation(file_path)

        for action in actions:
            if action.slide_index >= len(presentation.slides):
                continue  # Skip invalid slide references gracefully
            slide = presentation.slides[action.slide_index]
            for operation in action.operations:
                self._apply_operation(slide, operation)

        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        presentation.save(output_path)

    # --------------------------------------------------------------------- #
    # Helpers
    # --------------------------------------------------------------------- #

    def _extract_title_body(self, slide: Slide) -> tuple[str, List[str]]:
        title_text: str = ""
        body_texts: List[str] = []

        for shape in slide.shapes:
            if not getattr(shape, "has_text_frame", False):
                continue

            text = "\n".join(
                [
                    paragraph.text.strip()
                    for paragraph in shape.text_frame.paragraphs
                    if paragraph.text.strip()
                ]
            ).strip()

            if not text:
                continue

            if not title_text:
                title_text = text
            else:
                body_texts.append(text)

        return title_text, body_texts

    def _extract_notes(self, slide: Slide) -> str:
        notes_slide = getattr(slide, "notes_slide", None)
        if not notes_slide or not notes_slide.notes_text_frame:
            return ""

        return "\n".join(
            paragraph.text.strip()
            for paragraph in notes_slide.notes_text_frame.paragraphs
            if paragraph.text.strip()
        ).strip()

    def _apply_operation(self, slide: Slide, operation: ActionOperation) -> None:
        """Apply a single operation to the target regions of a slide."""

        targets = self._resolve_targets(slide, operation.target)

        include_notes = targets["include_notes"]

        if operation.op == "replace_text":
            if operation.text is None:
                return
            for shape in targets["text_shapes"]:
                self._set_shape_text(shape, operation.text)
            if include_notes:
                self._set_notes_text(slide, operation.text)
        elif operation.op == "simplify_text":
            for shape in targets["text_shapes"]:
                simplified = self._simplify(self._get_shape_text(shape))
                self._set_shape_text(shape, simplified)
            if include_notes:
                simplified = self._simplify(self._extract_notes(slide))
                self._set_notes_text(slide, simplified)
        elif operation.op == "summarise_bullets":
            for shape in targets["text_shapes"]:
                summary = self._summarise_bullets(self._get_shape_text(shape))
                self._set_shape_text(shape, summary)
            if include_notes:
                summary = self._summarise_bullets(self._extract_notes(slide))
                self._set_notes_text(slide, summary)
        elif operation.op == "add_note":
            if operation.text is None:
                return
            self._append_note(slide, operation.text)
        else:
            # Placeholder: image/chart suggestions, grammar fixes, etc.
            return

    def _resolve_targets(self, slide: Slide, target: str) -> dict:
        """Return the shapes/sections referenced by an operation."""

        title_shape = self._get_title_shape(slide)
        body_shapes = list(self._get_body_shapes(slide))

        text_shapes: List[BaseShape] = []
        if target in {"title", "all"} and title_shape is not None:
            text_shapes.append(title_shape)
        if target in {"body", "all"}:
            text_shapes.extend(body_shapes)

        include_notes = target in {"notes", "all"}

        return {"text_shapes": text_shapes, "include_notes": include_notes}

    def _get_title_shape(self, slide: Slide) -> Optional[BaseShape]:
        for shape in slide.shapes:
            if getattr(shape, "has_text_frame", False):
                text = self._get_shape_text(shape)
                if text:
                    return shape
        return None

    def _get_body_shapes(self, slide: Slide) -> Iterable[BaseShape]:
        title_found = False
        for shape in slide.shapes:
            if not getattr(shape, "has_text_frame", False):
                continue
            text = self._get_shape_text(shape)
            if not text:
                continue
            if not title_found:
                title_found = True
                continue
            yield shape

    def _get_shape_text(self, shape: BaseShape) -> str:
        return "\n".join(paragraph.text for paragraph in shape.text_frame.paragraphs).strip()

    def _set_shape_text(self, shape: BaseShape, text: str) -> None:
        text_frame = shape.text_frame
        text_frame.clear()
        text_frame.text = text.strip()

    def _append_note(self, slide: Slide, note: str) -> None:
        notes_slide = slide.notes_slide
        text_frame = notes_slide.notes_text_frame
        existing = self._extract_notes(slide)
        new_text = f"{existing}\n{note.strip()}" if existing else note.strip()
        text_frame.clear()
        text_frame.text = new_text

    def _set_notes_text(self, slide: Slide, text: str) -> None:
        notes_slide = slide.notes_slide
        text_frame = notes_slide.notes_text_frame
        text_frame.clear()
        text_frame.text = text.strip()

    def _simplify(self, text: str) -> str:
        """Placeholder text simplification."""

        text = text.strip()
        if len(text) <= 200:
            return text
        return f"{text[:200].rstrip()}..."

    def _summarise_bullets(self, text: str) -> str:
        """Placeholder bullet summarization (keep first 3 lines)."""

        if not text:
            return text
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        if len(lines) <= 3:
            return "\n".join(lines)
        return "\n".join(lines[:3]) + "\n..."

