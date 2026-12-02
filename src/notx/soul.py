"""Load the operator-editable NotX SOUL without treating it as a security policy."""
from __future__ import annotations

from pathlib import Path

from .config import CONFIG_DIR

MAX_SOUL_CHARS = 20_000
PROJECT_SOUL = Path(__file__).resolve().parents[2] / "SOUL.md"
PACKAGED_SOUL = Path(__file__).with_name("SOUL.md")


def soul_path() -> Path:
    """Return the preferred operator-owned SOUL path."""
    local = CONFIG_DIR / "SOUL.md"
    if local.is_file():
        return local
    return PROJECT_SOUL if PROJECT_SOUL.is_file() else PACKAGED_SOUL


def read_soul() -> str:
    try:
        with soul_path().open(encoding="utf-8") as stream:
            content = stream.read(MAX_SOUL_CHARS + 1)
    except FileNotFoundError:
        return ""
    except UnicodeError:
        raise RuntimeError("SOUL.md must contain valid UTF-8.") from None
    except OSError:
        raise RuntimeError("Cannot read SOUL.md.") from None
    if len(content) > MAX_SOUL_CHARS:
        raise RuntimeError(f"SOUL.md exceeds the {MAX_SOUL_CHARS:,}-character limit.")
    return content.strip()


def write_local_soul(content: str) -> Path:
    """Save a user-provided SOUL locally; caller must obtain consent before calling."""
    if not isinstance(content, str) or not content.strip():
        raise ValueError("SOUL content cannot be empty.")
    if len(content) > MAX_SOUL_CHARS:
        raise ValueError(f"SOUL.md cannot exceed the {MAX_SOUL_CHARS:,}-character limit.")
    from .storage import atomic_write_text
    target = CONFIG_DIR / "SOUL.md"
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    normalized = content.rstrip()
    atomic_write_text(target, normalized + ("\n" if len(normalized) < MAX_SOUL_CHARS else ""))
    return target
