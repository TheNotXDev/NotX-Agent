"""Local persistent operator notes with process-safe updates."""
from __future__ import annotations

from datetime import datetime, timezone

from .config import CONFIG_DIR
from .storage import file_lock, read_json, write_json

MEMORY_FILE = CONFIG_DIR / "memory.json"
MAX_NOTE_CHARS = 10_000
MAX_NOTES = 1_000


def _read() -> list[dict[str, str]]:
    data = read_json(MEMORY_FILE, [])
    if not isinstance(data, list) or len(data) > MAX_NOTES or any(
        not isinstance(item, dict)
        or not isinstance(item.get("text"), str)
        or not item["text"].strip() or len(item["text"]) > MAX_NOTE_CHARS
        or not isinstance(item.get("created_at"), str)
        for item in data
    ):
        raise RuntimeError("Memory store is invalid or exceeds the supported size.")
    return data


def add_note(text: str) -> dict[str, str]:
    if not isinstance(text, str):
        raise ValueError("A memory note must be text.")
    cleaned = text.strip()
    if not cleaned:
        raise ValueError("A memory note cannot be empty.")
    if len(cleaned) > MAX_NOTE_CHARS:
        raise ValueError(f"A memory note cannot exceed {MAX_NOTE_CHARS:,} characters.")
    note = {"text": cleaned, "created_at": datetime.now(timezone.utc).isoformat()}
    CONFIG_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
    with file_lock(MEMORY_FILE):
        notes = _read()
        if len(notes) >= MAX_NOTES:
            raise RuntimeError(f"Memory is full; the limit is {MAX_NOTES} notes. Delete old notes first.")
        notes.append(note)
        write_json(MEMORY_FILE, notes)
    return note


def list_notes(limit: int | None = None) -> list[dict[str, str]]:
    with file_lock(MEMORY_FILE):
        notes = _read()
    if limit is None:
        return notes
    if not isinstance(limit, int):
        raise ValueError("Memory limit must be an integer.")
    if limit <= 0:
        return []
    return notes[-limit:]


def search_notes(query: str) -> list[dict[str, str]]:
    if not isinstance(query, str):
        raise ValueError("A search query must be text.")
    term = query.strip().casefold()
    if not term:
        raise ValueError("A search query is required.")
    with file_lock(MEMORY_FILE):
        notes = _read()
    return [note for note in notes if term in note["text"].casefold()]


def delete_note(index: int, *, expected: dict | None = None) -> dict[str, str]:
    if not isinstance(index, int) or isinstance(index, bool) or index < 1:
        raise ValueError("Memory note numbers start at 1.")
    with file_lock(MEMORY_FILE):
        notes = _read()
        if index > len(notes):
            raise ValueError("Memory note not found.")
        if expected is not None and notes[index - 1] != expected:
            raise ValueError("Memory changed; list the notes and confirm again.")
        removed = notes.pop(index - 1)
        write_json(MEMORY_FILE, notes)
    return removed


def clear_notes() -> int:
    with file_lock(MEMORY_FILE):
        notes = _read()
        write_json(MEMORY_FILE, [])
    return len(notes)
