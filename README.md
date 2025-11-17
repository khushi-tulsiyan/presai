# PresAI

## Backend setup

```
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Environment variables

Set the following before running the server so the future LLM features can reach the provider of your choice:

- `OPENAI_API_KEY`
- `OPENAI_API_BASE` (defaults to `https://api.openai.com/v1`)
- `OPENAI_MODEL_NAME` (defaults to `gpt-4o-mini`)

## API overview

All routes live under `/api/v1/presentation`:

- `POST /upload` – multipart `.pptx` upload, returns `file_id`
- `GET /metadata/{file_id}` – extract slide metadata JSON
- `POST /apply_actions` – apply LLM-driven slide operations, returns edited path
- `POST /plan_edits` – invoke the LLM planner to produce a summary + `SlideAction` JSON
- `POST /init`, `/focus`, `/edit`, `/visual`, `/polish` – AI agent stubs for future logic

Use `GET /health` to verify the service is running. All uploaded/edited files are stored under `backend/storage/`.

### Example: planning edits

```
curl -X POST http://localhost:8000/api/v1/presentation/plan_edits ^
  -H "Content-Type: application/json" ^
  -d "{ 
        \"file_id\": \"<your-file-id>\",
        \"slide_indices\": [0,1],
        \"user_goal\": \"Make deck more concise for exec review\",
        \"tone\": \"professional\",
        \"constraints\": [\"Keep slide count the same\", \"Limit bullets to 3 each\"]
      }"
```