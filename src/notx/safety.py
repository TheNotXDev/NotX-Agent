"""Persistent emergency stop state controlled by the operator."""
from __future__ import annotations

import uuid

from .config import CONFIG_DIR
from .storage import atomic_write_text, file_lock

STOP_FILE = CONFIG_DIR / "STOP"


def is_stopped() -> bool:
    return STOP_FILE.exists()


def stop_token() -> str | None:
    """Read the current stop generation so an old resume cannot clear a newer stop."""
    with file_lock(STOP_FILE):
        try:
            return STOP_FILE.read_text(encoding="utf-8").strip()
        except FileNotFoundError:
            return None


def emergency_stop() -> str:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    token = uuid.uuid4().hex
    with file_lock(STOP_FILE):
        atomic_write_text(STOP_FILE, token + "\\n")
    return token


def resume(expected_token: str | None = None) -> bool:
    """Clear the stop only if it is still the generation the operator confirmed."""
    with file_lock(STOP_FILE):
        try:
            current = STOP_FILE.read_text(encoding="utf-8").strip()
        except FileNotFoundError:
            return False
        if expected_token is not None and current != expected_token:
            return False
        try:
            STOP_FILE.unlink()
        except FileNotFoundError:
            return False
        return True


def require_running() -> None:
    if is_stopped():
        raise RuntimeError("NotX is stopped. Run 'notx resume' and confirm twice.")
