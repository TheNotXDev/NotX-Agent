"""Operator approval policy with bounded timeout reminders."""
from __future__ import annotations

import os
import select
import sys
import time
import threading
import unicodedata
from contextvars import ContextVar
from contextlib import contextmanager
from typing import Callable

from .safety import require_running

VALID_MODES = ("always_ask", "always_approval")
VALID_RISKS = ("low", "medium", "high", "critical")
DEFAULT_TIMEOUT_SECONDS = 300
DEFAULT_RETRIES = 3
_PROMPT_LOCK = threading.Lock()
_MAX_REPLY = 256
_gateway_approval_ask = ContextVar("notx_gateway_approval_ask", default=None)


@contextmanager
def gateway_approval_ask(handler):
    """Route approval prompts for one gateway objective to its authenticated UI."""
    token = _gateway_approval_ask.set(handler)
    try:
        yield
    finally:
        _gateway_approval_ask.reset(token)


def approval_mode(config: dict) -> str:
    section = config.get("approval", {})
    mode = section.get("mode", "always_ask") if isinstance(section, dict) else "always_ask"
    return mode if mode in VALID_MODES else "always_ask"


def set_approval_mode(mode: str) -> None:
    if mode not in VALID_MODES:
        raise ValueError("Approval mode must be always_ask or always_approval.")
    from .config import update_config
    update_config(lambda cfg: cfg.update({"approval": {"mode": mode}}))


def objective_policy(config: dict) -> str:
    approval = config.get("approval", {})
    if not isinstance(approval, dict):
        return "suggest"
    value = approval.get("policy", "legacy")
    return value if value in ("legacy", "suggest", "ask", "trusted") else "suggest"


def set_objective_policy(policy: str, root=None) -> None:
    from pathlib import Path
    from .config import update_config
    if policy not in ("suggest", "ask", "trusted"):
        raise ValueError("Invalid objective policy.")
    if policy == "trusted":
        if not root or not Path(root).is_dir():
            raise ValueError("Trusted needs an existing --root directory for workspace reads.")
        root = str(Path(root).resolve(strict=True))
    elif root is not None:
        raise ValueError("--root applies only to Trusted.")
    update_config(lambda cfg: cfg.update(approval={
        "mode": "always_ask", "policy": policy, "trusted_root": root,
    }))


def requires_approval(config: dict, risk: str) -> bool:
    if risk not in VALID_RISKS:
        raise ValueError(f"Unknown action risk: {risk}")
    if risk in ("high", "critical"):
        return True
    return objective_policy(config) != "legacy" or approval_mode(config) == "always_ask"


def _readline_timeout(timeout_seconds: int) -> str | None:
    """Read one terminal line with a timeout on Windows, POSIX, and Termux."""
    if timeout_seconds <= 0:
        raise ValueError("Approval timeout must be positive.")
    try:
        if not sys.stdin.isatty():
            return ""
        fd = sys.stdin.fileno()
    except (AttributeError, OSError, ValueError):
        return ""
    deadline = time.monotonic() + timeout_seconds
    if os.name == "nt":
        import msvcrt
        chars: list[str] = []
        overflow = False
        while time.monotonic() < deadline:
            require_running()
            if msvcrt.kbhit():
                char = msvcrt.getwch()
                if char in ("\x00", "\xe0"):
                    msvcrt.getwch()
                    continue
                if char in ("\r", "\n"):
                    print()
                    return "" if overflow else "".join(chars)
                if char == "\003":
                    raise KeyboardInterrupt
                if char == "\b":
                    if chars:
                        chars.pop()
                        print("\b \b", end="", flush=True)
                    continue
                if len(chars) == _MAX_REPLY or not char.isprintable():
                    overflow = True
                    continue
                chars.append(char)
                print(char, end="", flush=True)
            else:
                time.sleep(0.05)
        print()
        return None

    import termios
    try:
        if not termios.tcgetattr(fd)[3] & termios.ICANON:
            return ""
        while (remaining := deadline - time.monotonic()) > 0:
            require_running()
            ready, _, _ = select.select([fd], [], [], min(remaining, 0.1))
            if ready:
                break
        else:
            termios.tcflush(fd, termios.TCIFLUSH)
            print()
            return None
        raw = os.read(fd, _MAX_REPLY + 2)
        if not raw.endswith(b"\n"):
            termios.tcflush(fd, termios.TCIFLUSH)
            return ""
        return raw[:-1].decode("ascii")
    except (OSError, ValueError, termios.error):
        return ""


def _safe_action_text(action: str) -> str:
    """Escape terminal control characters in untrusted action descriptions."""
    return "".join(
        (char.encode("unicode_escape").decode("ascii") if unicodedata.category(char) in ("Cf", "Zl", "Zp") else char) if ord(char) >= 32 and not 127 <= ord(char) <= 159
        else f"\\x{ord(char):02x}"
        for char in action
    )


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
    if objective_policy(config) == "suggest":
        return False
    if not requires_approval(config, risk):
        return True
    gateway_handler = _gateway_approval_ask.get()
    gateway_request = ask is None and gateway_handler is not None
    if gateway_request:
        ask = lambda prompt: gateway_handler(action, risk, prompt, timeout_seconds)
        notify = lambda _message: None
    high_risk = risk in ("high", "critical")
    safe_action = _safe_action_text(action)
    prompt = (
        f"High-risk action: {safe_action}. Type Approve or Cancel: "
        if high_risk else f"Approve action: {safe_action} [y/N]: "
    )
    lock_acquired = _PROMPT_LOCK.acquire(blocking=False) if not gateway_request else False
    if not gateway_request and not lock_acquired:
        return False
    try:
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
            if not isinstance(response, str):
                return False
            answer = response.strip().casefold()
            if high_risk:
                # The high-risk prompt accepts only Approve; every other response cancels.
                return response == "Approve"
            # Any explicit non-affirmative response, including natural-language refusal, cancels.
            return answer in ("y", "yes")
        notify("Approval timed out or was not granted. Action cancelled.")
        return False
    finally:
        if lock_acquired:
            _PROMPT_LOCK.release()
