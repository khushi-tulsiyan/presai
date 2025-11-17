# Presentation AI Agent Architecture

This document captures the current state of the PresAI “Cursor-like” presentation editor. It summarizes both backend and frontend structures, their responsibilities, and how data flows through the system.

---

## Backend (FastAPI)

### Directory overview

| Path | Responsibility |
| --- | --- |
| `backend/app/main.py` | FastAPI factory, wires routers, ensures storage dir exists, exposes `/health`. |
| `backend/app/api/v1/routes.py` | All `/api/v1/presentation/*` routes (upload, metadata, planning, apply, future stubs). |
| `backend/app/core/config.py` | Centralizes env (`OPENAI_API_KEY`, `OPENAI_API_BASE`, `OPENAI_MODEL_NAME`). |
| `backend/app/core/storage.py` | Resolves/creates the `backend/storage/` directory used for uploaded & edited decks. |
| `backend/app/schemas/` | Pydantic models (`SlideMetadata`, `SlideAction`, `PlanEditsRequest`, etc.). |
| `backend/app/services/slide_service.py` | Reads PPTX files, extracts metadata, applies `SlideAction` operations via `python-pptx`. |
| `backend/app/services/llm_service.py` | Wraps OpenAI-compatible chat completions to produce summaries + `SlideAction` plans. |

### API endpoints

All live under `/api/v1/presentation`:

| Endpoint | Method | Purpose |
| --- | --- | --- |
| `/upload` | POST multipart (`file`) | Stores `.pptx`, returns `{file_id, path}`. |
| `/metadata/{file_id}` | GET | Loads stored PPTX, returns `PresentationMetadataResponse`. |
| `/plan_edits` | POST JSON (`PlanEditsRequest`) | Calls LLM, returns `{summary, actions[]}`. |
| `/apply_actions` | POST JSON (`ApplyActionsRequest`) | Runs `SlideService.apply_actions`, saves edited PPTX, returns `{output_path}`. |
| `/init`, `/focus`, `/edit`, `/visual`, `/polish` | POST | Placeholder agent hooks for future conversational flows. |
| `/health` | GET | Simple status check (outside router). |

### Slide metadata flow

1. User uploads a PPTX via `/upload`; backend writes file to `backend/storage/{file_id}.pptx`.
2. `/metadata/{file_id}` instantiates `SlideService` and loads the PPTX with `python-pptx`.
3. For each slide the service collects:
   - First text frame → `title`.
   - Remaining text frames → concatenated `body`.
   - Notes frame (if present) → `notes`.
4. Response payload: `{"slides": [SlideMetadata, ...]}` which the frontend renders for selection.

### LLM planning flow

1. Frontend invokes `/plan_edits` with `file_id`, selected `slide_indices`, `user_goal`, `tone`, and `constraints`.
2. Route loads slide metadata again and filters to the requested indices.
3. Dependency `get_llm_service()` produces a singleton `LLMService` with env-derived API credentials.
4. `LLMService.plan_edits`:
   - Builds a system/user prompt containing compact slide JSON + goals/constraints.
   - Calls the OpenAI-compatible `/chat/completions` endpoint via `httpx`.
   - Expects JSON: `{ "summary": "...", "actions": [SlideAction, ...] }`.
   - Parses, validates with Pydantic, and returns `(summary, actions)`; invalid items are logged/dropped.
5. `/plan_edits` re-serializes actions via `.model_dump()` for transport to the client.

### PPTX editing flow

1. Frontend sends filtered actions to `/apply_actions`.
2. Route resolves original PPTX path, creates an output path `storage/{file_id}_edited.pptx`.
3. `SlideService.apply_actions` iterates slide-by-slide:
   - Maps operations to target shapes (title, body, notes).
   - Supported ops: `replace_text`, `simplify_text`, `summarise_bullets`, `add_note` (others are TODO placeholders).
   - Uses helper transforms (truncate for simplify, first-three-lines for summarise).
4. Edited presentation is saved to disk and the path is sent back to the UI for download or further review.

---

## Frontend (Next.js + Tailwind)

### Directory overview

| Path | Responsibility |
| --- | --- |
| `frontend/src/app/page.tsx` | Single-page agent UI (App Router). |
| `frontend/src/lib/api.ts` | Fetch helpers pointing to `NEXT_PUBLIC_API_BASE_URL` (default local FastAPI). |
| `frontend/src/types/presentation.ts` | Shared TypeScript types mirroring backend schemas. |
| `frontend/src/app/globals.css` + Tailwind config | Global styling + utility classes. |

### UI workflow

1. **Mode toggle** (`work` / `personal`) influences UI context (logic-ready for future branching).
2. **Upload**: `<input type="file">` → `uploadPresentation()` → store `file_id`.
3. **Load slides**: click “Load Slides” → `fetchMetadata()` → render cards with title/snippet + selection checkboxes.
4. **Plan edits**:
   - User enters instruction, picks tone, hits “Plan Edits”.
   - Calls `planEdits()` with selected slide indices and default constraints.
   - UI shows the LLM `summary`, groups actions by slide, and renders human-readable operation descriptions with enable/disable toggles.
5. **Apply edits**:
   - UI filters out unchecked operations, calls `applyActions()` with remaining actions.
   - Displays edited file path and logs “Last result” (instruction, slide count, output path).
6. **Feedback**: Status/error banners, disabled buttons during in-flight requests, and persistent plan history cues create a Cursor-like agent experience.

---

## Frontend ↔ Backend request cycle

1. Upload PPTX (`/upload`) → receive `file_id`.
2. Fetch metadata (`/metadata/{file_id}`) → render slides & allow selection.
3. Plan edits (`/plan_edits`) → receive summary + candidate `SlideAction`s → user reviews/toggles.
4. Apply edits (`/apply_actions`) with vetted actions → receive edited output path.
5. (Future) expose download link or follow-up prompts referencing prior plan results.

---

## Future extension points

- **LLM strategy**: swap in streaming support, multimodal prompts, or agent loops; add retries and observability hooks.
- **Operation coverage**: implement remaining ops (`add_image_suggestion`, `add_chart_suggestion`, `fix_grammar`, `align_headings`) and richer slide layout manipulations.
- **Persistence**: track sessions & version history in a database; support multi-user collaboration.
- **Auth & secrets**: integrate OAuth/session auth plus secure secret management for LLM credentials.
- **Frontend polish**: render actual thumbnails, add drag-to-select, conversational history, and direct download buttons for edited decks.
- **Testing**: add FastAPI + React unit/integration tests (e.g., Playwright) plus PPTX fixture-based regression tests.

---

*TODO (future): document infrastructure/deployment model once CI/CD or hosting choices are defined.*

