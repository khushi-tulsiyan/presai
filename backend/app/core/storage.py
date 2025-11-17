"""Utility helpers for managing the local storage directory."""

from pathlib import Path

_STORAGE_DIR = Path(__file__).resolve().parents[2] / "storage"


def ensure_storage_dir() -> Path:
    """Create and return the storage directory."""

    _STORAGE_DIR.mkdir(parents=True, exist_ok=True)
    return _STORAGE_DIR


def get_storage_dir() -> Path:
    """Return the storage directory path (does not create)."""

    return _STORAGE_DIR

