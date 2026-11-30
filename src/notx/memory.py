"""Simple local persistent notes store."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from .config import CONFIG_DIR

MEMORY_FILE = CONFIG_DIR / "memory.json"


def _read() -> list[dict[str, str]]:
    if not MEMORY_FILE.exists():
        return []
    try:
        data = json.loads(MEMORY_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Cannot read memory store: {exc}") from exc
    if not isinstance(data, list):
        raise RuntimeError("Memory store is invalid.")
    return data


def add_note(text: str) -> dict[str, str]:
    note = {"text": text, "created_at": datetime.now(timezone.utc).isoformat()}
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    notes = _read()
    notes.append(note)
    temporary = MEMORY_FILE.with_suffix(".tmp")
    temporary.write_text(json.dumps(notes, indent=2) + "\n", encoding="utf-8")
    try:
        temporary.chmod(0o600)
    except OSError:
        pass
    temporary.replace(MEMORY_FILE)
    return note


def list_notes() -> list[dict[str, str]]:
    return _read()
