"""Confirmed terminal command execution with access checks and stop monitoring."""
from __future__ import annotations

import os
import signal
import subprocess
import time

from .config import load_config
from .safety import is_stopped, require_running


def run_command(command: list[str], *, confirmed: bool = False) -> int:
    require_running()
    if not confirmed:
        raise PermissionError("Terminal commands require explicit operator confirmation.")
    if not isinstance(command, list) or not command or any(not isinstance(part, str) for part in command):
        raise ValueError("Command must be a non-empty list of strings.")
    access = load_config().get("access", {})
    mode = access.get("mode", "standard")
    allowed = access.get("allowed_tools", [])
    if mode != "full" and not (mode == "custom" and "terminal" in allowed):
        raise PermissionError("Terminal access is not authorized by the current access profile.")
    if is_stopped():
        raise RuntimeError("NotX is stopped; terminal execution is blocked.")
    process = subprocess.Popen(command, start_new_session=(os.name == "posix"))
    try:
        while process.poll() is None:
            if is_stopped():
                _terminate(process)
                return 130
            time.sleep(0.2)
        return int(process.returncode or 0)
    except KeyboardInterrupt:
        _terminate(process)
        raise


def _terminate(process: subprocess.Popen) -> None:
    try:
        if os.name == "posix":
            os.killpg(process.pid, signal.SIGTERM)
        else:
            process.terminate()
    except ProcessLookupError:
        return
    try:
        process.wait(timeout=3)
    except subprocess.TimeoutExpired:
        try:
            if os.name == "posix":
                os.killpg(process.pid, signal.SIGKILL)
            else:
                process.kill()
        except ProcessLookupError:
            pass
        process.wait()
