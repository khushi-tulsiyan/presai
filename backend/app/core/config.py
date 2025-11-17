"""Application configuration utilities."""

from functools import lru_cache
import os


class Settings:
    """Basic settings object that centralizes env lookups.

    Later we can expand this into a full Pydantic `BaseSettings`
    implementation once the configuration surface grows.
    """

    def __init__(self) -> None:
        self.openai_api_key = os.getenv("OPENAI_API_KEY", "")
        self.openai_api_base = os.getenv("OPENAI_API_BASE", "https://api.openai.com/v1")
        self.openai_model_name = os.getenv("OPENAI_MODEL_NAME", "gpt-4o-mini")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance."""

    return Settings()

