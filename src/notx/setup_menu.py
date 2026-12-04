"""Portable interactive setup menus with Termux-friendly arrow navigation."""
from __future__ import annotations

from contextlib import contextmanager
import os
import sys


class CancelSetup(Exception):
    """The operator left the menu without making a selection."""


@contextmanager
def _terminal_keys():
    """Read one navigation key without requiring third-party terminal packages."""
    if os.name == "nt":
        import msvcrt

        def key():
            value = msvcrt.getwch()
            if value in ("\\x00", "\\xe0"):
                return {"H": "up", "P": "down", "K": "back", "M": "enter"}.get(msvcrt.getwch())
            return {"\\r": "enter", "\\x1b": "back", "\\x03": "interrupt"}.get(value)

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
            if value == b"\\x1b":
                if select.select([fd], [], [], 0.12)[0]:
                    prefix = os.read(fd, 1)
                    if prefix in (b"[", b"O"):
                        if select.select([fd], [], [], 0.12)[0]:
                            return {
                                b"A": "up", b"B": "down",
                                b"C": "enter", b"D": "back",
                            }.get(os.read(fd, 1))
                    return "back"
                return "back"
            return {
                b"": "back", b"\\r": "enter", b"\\n": "enter",
                b"\\x03": "interrupt",
            }.get(value)

        yield key
    finally:
        termios.tcsetattr(fd, termios.TCSANOW, before)


def _render(prompt: str, options: tuple[str, ...], index: int, *, redraw=False):
    """Render the whole choice list; redraw in place after arrow navigation."""
    lines = [prompt, ""]
    for number, option in enumerate(options):
        marker = "❯" if number == index else " "
        lines.append(f"  {marker} {number + 1:>2}. {option}")
    lines.append("")
    lines.append("  ↑/↓ Navigate   Enter Select   ←/Esc Back")
    if redraw:
        sys.stdout.write(f"\\x1b[{len(lines)}A")
        for line in lines:
            sys.stdout.write("\\r\\x1b[2K" + line + "\\n")
        sys.stdout.flush()
    else:
        print("\\n".join(lines), flush=True)


def choose(prompt: str, options: tuple[str, ...], *, default: str | None = None, line: bool = False) -> str:
    """Select by arrows in a terminal, otherwise by number or name.

    The full list remains visible while navigating, which works in Android
    Termux and ordinary ANSI terminals. line=True forces the simple fallback.
    """
    if not options:
        raise ValueError("A menu needs at least one option.")
    if default is not None and default not in options:
        raise ValueError("The default menu choice must be one of the available options.")
    if not line and sys.stdin.isatty() and sys.stdout.isatty() and os.environ.get("TERM") != "dumb":
        index = options.index(default) if default is not None else 0
        try:
            with _terminal_keys() as read:
                _render(prompt, options, index)
                while True:
                    key = read()
                    while key is None:
                        key = read()
                    if key == "up":
                        index = (index - 1) % len(options)
                        _render(prompt, options, index, redraw=True)
                    elif key == "down":
                        index = (index + 1) % len(options)
                        _render(prompt, options, index, redraw=True)
                    elif key == "enter":
                        return options[index]
                    elif key == "back":
                        raise CancelSetup
                    elif key == "interrupt":
                        raise KeyboardInterrupt
        except OSError:
            pass  # Some IDE consoles expose a TTY without a usable terminal driver.
    print("  " + "  ".join(f"{n}. {value}" for n, value in enumerate(options, 1)))
    raw = input(prompt + " ").strip().lower()
    if raw in ("back", "escape", "cancel", "\\x1b"):
        raise CancelSetup
    if raw and raw.isascii() and raw.isdecimal() and len(raw) <= 4 and 1 <= int(raw) <= len(options):
        return options[int(raw) - 1]
    return default if not raw and default is not None else raw
