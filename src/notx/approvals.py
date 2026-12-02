"""Operator approval policy with bounded timeout reminders."""
from __future__ import annotations

import os
import select
import sys
import time
import unicodedata
from typing import Callable

VALID_MODES = ("always_ask", "always_approval")
VALID_RISKS = ("low", "medium", "high", "critical")
DEFAULT_TIMEOUT_SECONDS = 300
DEFAULT_RETRIES = 3


def approval_mode(config: dict) -> str:
    section = config.get("approval", {})
    mode = section.get("mode", "always_ask") if isinstance(section, dict) else "always_ask"
    return mode if mode in VALID_MODES else "always_ask"


def set_approval_mode(mode: str) -> None:
    if mode not in VALID_MODES:
        raise ValueError("Approval mode must be always_ask or always_approval.")
    from .config import update_config
    update_config(lambda cfg: cfg.update({"approval": {"mode": mode}}))


def requires_approval(config: dict, risk: str) -> bool:
    if risk not in VALID_RISKS:
        raise ValueError(f"Unknown action risk: {risk}")
    if risk in ("high", "critical"):
        return True
    return approval_mode(config) == "always_ask"


def _readline_timeout(timeout_seconds: int) -> str | None:
    """Read one terminal line with a timeout on Windows, POSIX, and Termux."""
    if timeout_seconds <= 0:
        raise ValueError("Approval timeout must be positive.")
    if not sys.stdin.isatty():
        return None
    deadline = time.monotonic() + timeout_seconds
    if os.name == "nt":
        import msvcrt
        chars: list[str] = []
        while time.monotonic() < deadline:
            if msvcrt.kbhit():
                char = msvcrt.getwch()
                if char in ("\x00", "\xe0"):
                    msvcrt.getwch()
                    continue
                if char in ("\r", "\n"):
                    print()
                    return "".join(chars)
                if char == "\003":
                    raise KeyboardInterrupt
                if char == "\b":
                    if chars:
                        chars.pop()
                        print("\b \b", end="", flush=True)
                    continue
                chars.append(char)
                print(char, end="", flush=True)
                continue
            time.sleep(0.05)
        print()
        return None
    fd = sys.stdin.fileno()
    line = bytearray()
    while (remaining := deadline - time.monotonic()) > 0:
        ready, _, _ = select.select([fd], [], [], remaining)
        if not ready:
            break
        # A readable descriptor only guarantees some input, not a complete line.
        char = os.read(fd, 1)
        if not char:
            return None
        line.extend(char)
        if char == b"\n":
            return line.decode(sys.stdin.encoding or "utf-8", errors=sys.stdin.errors or "replace").rstrip("\r\n")
    print()
    return None


def request_approval(
    action: str,
    risk: str,
    *,
    config: dict,
    ask: Callable[[str], str] | None = None,
    timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
    retries: int = DEFAULT_RETRIES,
    notify: Callable[[str], None] = print,
) -> bool:
    """Ask up to four times by default; silence/timeouts always cancel.

    `retries` is the number of reminders after the initial request. High-risk
    actions require the exact word Approve; all other responses cancel.
    """
    if not isinstance(action, str) or not action.strip():
        raise ValueError("An action description is required.")
    if risk not in VALID_RISKS:
        raise ValueError(f"Unknown action risk: {risk}")
    if not isinstance(retries, int) or isinstance(retries, bool) or not 0 <= retries <= 10:
        raise ValueError("Approval retries must be between 0 and 10.")
    if not isinstance(timeout_seconds, int) or isinstance(timeout_seconds, bool) or timeout_seconds <= 0:
        raise ValueError("Approval timeout must be a positive number of seconds.")
    if not requires_approval(config, risk):
        return True
    high_risk = risk in ("high", "critical")
    action = "".join(
        char.encode("unicode_escape").decode("ascii")
        if unicodedata.category(char) in ("Cc", "Cf", "Zl", "Zp") else char
        for char in action
    )
    prompt = (
        f"High-risk action: {action}. Type Approve or Cancel: "
        if high_risk else f"Approve action: {action} [y/N]: "
    )
    for attempt in range(retries + 1):
        if attempt:
            notify(f"Approval reminder {attempt}/{retries}: still waiting for your decision.")
        if ask is not None:
            try:
                response = ask(prompt)
            except (EOFError, TimeoutError):
                response = None
        else:
            notify(prompt + f"(timeout in {timeout_seconds}s)")
            response = _readline_timeout(timeout_seconds)
        if response is None:
            continue
        if high_risk:
            return response.strip() == "Approve"
        answer = response.strip().casefold()
        # Any explicit non-affirmative response, including natural-language refusal, cancels.
        return answer in ("y", "yes")
    notify("Approval timed out or was not granted. Action cancelled.")
    return False
