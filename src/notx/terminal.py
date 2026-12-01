"""Confirmed terminal command execution with access checks and stop monitoring."""
from __future__ import annotations

import math
import os
import signal
import subprocess
import sys
import time

from .access import tool_is_allowed
from .config import load_config
from .safety import is_stopped, require_running


def run_command(command: list[str], *, confirmed: bool = False, timeout: float = 300) -> int:
    require_running()
    if not confirmed:
        raise PermissionError("Terminal commands require explicit operator confirmation.")
    if not isinstance(command, list) or not command or not isinstance(command[0], str) or not command[0] or any(
        not isinstance(part, str) for part in command
    ):
        raise ValueError("Command must be a list with a non-empty executable and string arguments.")
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("Command timeout must be a finite positive number of seconds.")
    if not tool_is_allowed(load_config(), "terminal"):
        raise PermissionError("Terminal access is not authorized by the current access profile.")
    if is_stopped():
        raise RuntimeError("NotX is stopped; terminal execution is blocked.")
    process = subprocess.Popen(command, start_new_session=(os.name == "posix"))
    started = time.monotonic()
    try:
        while process.poll() is None:
            if is_stopped():
                _terminate(process, process_group=(os.name == "posix"))
                return 130
            if time.monotonic() - started >= timeout:
                _terminate(process, process_group=(os.name == "posix"))
                print(f"Command timed out after {timeout:g} seconds.", file=sys.stderr)
                return 124
            time.sleep(0.2)
        return int(process.returncode or 0)
    except KeyboardInterrupt:
        _terminate(process, process_group=(os.name == "posix"))
        raise


def _terminate(process: subprocess.Popen, *, process_group: bool = True) -> None:
    try:
        if process_group and os.name == "posix":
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


def run_command_capture(
    command: list[str],
    *,
    confirmed: bool = False,
    timeout: int = 60,
    max_output_bytes: int = 200_000,
    cwd: str | os.PathLike | None = None,
) -> dict:
    """Run an explicitly approved argv command, monitor stop/timeout, and bound returned output."""
    import threading

    require_running()
    if not confirmed:
        raise PermissionError("Terminal commands require explicit operator confirmation.")
    if not isinstance(command, list) or not command or not isinstance(command[0], str) or not command[0] or any(not isinstance(part, str) for part in command):
        raise ValueError("Command must contain a non-empty executable and string arguments.")
    if (
        isinstance(timeout, bool)
        or not isinstance(timeout, (int, float))
        or not math.isfinite(timeout)
        or timeout <= 0
    ):
        raise ValueError("Command timeout must be a finite positive number of seconds.")
    if isinstance(max_output_bytes, bool) or not isinstance(max_output_bytes, int) or max_output_bytes <= 0:
        raise ValueError("Command output limit must be a positive integer number of bytes.")
    if not tool_is_allowed(load_config(), "terminal"):
        raise PermissionError("Terminal access is not authorized by the current access profile.")
    require_running()
    process = subprocess.Popen(
        command,
        cwd=cwd,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        start_new_session=(os.name == "posix"),
    )
    captured = bytearray()

    def drain_output():
        assert process.stdout is not None
        while True:
            chunk = process.stdout.read(8192)
            if not chunk:
                break
            remaining = max_output_bytes + 1 - len(captured)
            if remaining > 0:
                captured.extend(chunk[:remaining])

    reader = threading.Thread(target=drain_output, daemon=True)
    reader.start()
    started = time.monotonic()
    timed_out = False
    stop_triggered = False
    try:
        while process.poll() is None:
            if is_stopped():
                stop_triggered = True
                _terminate(process)
                break
            if time.monotonic() - started >= timeout:
                timed_out = True
                _terminate(process)
                break
            time.sleep(0.1)
    except KeyboardInterrupt:
        _terminate(process)
        raise
    code = int(process.wait())
    reader.join(timeout=3)
    if process.stdout is not None:
        process.stdout.close()
    truncated = len(captured) > max_output_bytes
    text = bytes(captured[:max_output_bytes]).decode("utf-8", errors="replace")
    return {
        "exit_code": 130 if stop_triggered else code,
        "output": text,
        "truncated": truncated,
        "stopped": stop_triggered,
        "timed_out": timed_out,
    }
