"""Local persistent operator notes with process-safe updates."""
from __future__ import annotations

from datetime import datetime, timezone

from .config import CONFIG_DIR
from .storage import file_lock, read_json, write_json

MEMORY_FILE = CONFIG_DIR / "memory.json"


def _read() -> list[dict[str, str]]:
    data = read_json(MEMORY_FILE, [])
    if not isinstance(data, list) or any(
        not isinstance(item, dict)
        or not isinstance(item.get("text"), str)
        or not isinstance(item.get("created_at"), str)
        for item in data
    ):
        raise RuntimeError("Memory store is invalid.")
    return data


def add_note(text: str) -> dict[str, str]:
    cleaned = text.strip()
    if not cleaned:
        raise ValueError("A memory note cannot be empty.")
    if len(cleaned) > 10_000:
        raise ValueError("A memory note cannot exceed 10,000 characters.")
    note = {"text": cleaned, "created_at": datetime.now(timezone.utc).isoformat()}
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    with file_lock(MEMORY_FILE):
        notes = _read()
        notes.append(note)
        write_json(MEMORY_FILE, notes)
    return note


def list_notes(limit: int | None = None) -> list[dict[str, str]]:
    with file_lock(MEMORY_FILE):
        notes = _read()
    return notes if limit is None else notes[-max(0, limit):]
