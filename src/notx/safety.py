"""Persistent emergency stop state controlled by the operator."""
from .config import CONFIG_DIR

STOP_FILE=CONFIG_DIR/"STOP"

def is_stopped() -> bool:
    return STOP_FILE.exists()

def emergency_stop() -> None:
    CONFIG_DIR.mkdir(parents=True,exist_ok=True)
    STOP_FILE.write_text("NotX stopped by operator.\n",encoding="utf-8")
    try: STOP_FILE.chmod(0o600)
    except OSError: pass

def resume() -> None:
    if STOP_FILE.exists(): STOP_FILE.unlink()

def require_running() -> None:
    if is_stopped():
        raise RuntimeError("NotX is stopped. Run 'notx resume' and confirm twice.")
