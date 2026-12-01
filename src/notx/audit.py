"""Privacy-conscious local JSONL event logging for NotX."""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import CONFIG_DIR
from .storage import file_lock

LOG_DIR = CONFIG_DIR / "logs"
LOG_FILE = LOG_DIR / "events.jsonl"
MAX_LOG_BYTES = 2_000_000
_ALLOWED_FIELDS = {
    "component", "action", "status", "duration_ms", "error_type",
    "tool_name", "round", "call_count",
}


def log_event(event: str, **fields: Any) -> None:
    """Append a bounded event without recording prompts, arguments, outputs, or secrets.

    Logging is best-effort and must never interrupt agent execution.
    """
    try:
        if not isinstance(event, str) or not event or len(event) > 80:
            return
        record: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event": event,
        }
        for key, value in fields.items():
            if key not in _ALLOWED_FIELDS:
                continue
            if isinstance(value, (str, int, float, bool)) or value is None:
                if isinstance(value, str):
                    value = value[:160]
                record[key] = value
        encoded = (json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        with file_lock(LOG_FILE):
            try:
                if LOG_FILE.exists() and LOG_FILE.stat().st_size + len(encoded) > MAX_LOG_BYTES:
                    rotated = LOG_FILE.with_suffix(".jsonl.1")
                    try:
                        rotated.unlink()
                    except FileNotFoundError:
                        pass
                    os.replace(LOG_FILE, rotated)
            except OSError:
                pass
            descriptor = os.open(LOG_FILE, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
            try:
                os.write(descriptor, encoded)
            finally:
                os.close(descriptor)
            try:
                LOG_FILE.chmod(0o600)
            except OSError:
                pass
    except Exception:
        # Observability must not become a new failure mode for core execution.
        return
