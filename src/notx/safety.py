"""Persistent emergency stop state controlled by the operator."""
from .config import CONFIG_DIR
from .storage import atomic_write_text, file_lock

STOP_FILE = CONFIG_DIR / "STOP"


def is_stopped() -> bool:
    return STOP_FILE.exists()


def emergency_stop() -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    with file_lock(STOP_FILE):
        atomic_write_text(STOP_FILE, "NotX stopped by operator.\n")


def resume() -> None:
    with file_lock(STOP_FILE):
        try:
            STOP_FILE.unlink()
        except FileNotFoundError:
            pass


def require_running() -> None:
    if is_stopped():
        raise RuntimeError("NotX is stopped. Run 'notx resume' and confirm twice.")
