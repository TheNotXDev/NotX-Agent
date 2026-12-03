"""Small standard library menu used only by interactive setup."""
from __future__ import annotations

from contextlib import contextmanager
import os
import sys


class CancelSetup(Exception):
    """The operator left the menu without making a selection."""


@contextmanager
def _terminal_keys():
    if os.name == "nt":
        import msvcrt

        def key():
            value = msvcrt.getwch()
            if value in ("\x00", "\xe0"):
                return {"H": "up", "P": "down"}.get(msvcrt.getwch())
            return {"\r": "enter", "\x1b": "back", "\x03": "interrupt"}.get(value)

        yield key
        return

    import select
    import termios
    import tty

    fd = sys.stdin.fileno()
    before = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd)

        def key():
            value = os.read(fd, 1)
            if value == b"\x1b":
                if select.select([fd], [], [], 0.12)[0] and os.read(fd, 1) in (b"[", b"O"):
                    if select.select([fd], [], [], 0.12)[0]:
                        return {b"A": "up", b"B": "down"}.get(os.read(fd, 1))
                    return None
                return "back"
            return {b"": "back", b"\r": "enter", b"\n": "enter"}.get(value)

        yield key
    finally:
        termios.tcsetattr(fd, termios.TCSANOW, before)


def choose(prompt: str, options: tuple[str, ...], *, default: str | None = None, line: bool = False) -> str:
    """Select by arrows in a terminal, otherwise by number or name."""
    if not line and sys.stdin.isatty() and sys.stdout.isatty() and os.environ.get("TERM") != "dumb":
        index = options.index(default) if default is not None else 0
        try:
            with _terminal_keys() as read:
                print(prompt + " (↑/↓, Enter, Esc to cancel)", flush=True)
                while True:
                    print(f"  {index + 1}/{len(options)}: {options[index]}", flush=True)
                    while (key := read()) is None:
                        pass
                    if key == "up":
                        index = (index - 1) % len(options)
                    elif key == "down":
                        index = (index + 1) % len(options)
                    elif key == "enter":
                        return options[index]
                    elif key == "back":
                        raise CancelSetup
                    elif key == "interrupt":
                        raise KeyboardInterrupt
        except OSError:
            pass  # No usable terminal driver (for example, some IDE consoles).
    print("  " + "  ".join(f"{n}. {value}" for n, value in enumerate(options, 1)))
    raw = input(prompt + " ").strip().lower()
    if raw in ("back", "escape", "cancel", "\x1b"):
        raise CancelSetup
    if raw and raw.isascii() and raw.isdecimal() and len(raw) <= 4 and 1 <= int(raw) <= len(options):
        return options[int(raw) - 1]
    return default if not raw and default is not None else raw
