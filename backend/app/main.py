"""FastAPI application entrypoint."""

from fastapi import FastAPI

from app.api.v1.routes import router as presentation_router
from app.core.storage import ensure_storage_dir


def create_app() -> FastAPI:
    """Application factory to support future scaling/testing."""

    ensure_storage_dir()
    app = FastAPI(title="AI Presentation Agent")
    app.include_router(presentation_router)

    @app.get("/health", tags=["health"])
    async def healthcheck() -> dict:
        """Simple service health endpoint."""

        return {"status": "healthy"}

    return app


app = create_app()

