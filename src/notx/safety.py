"""Persistent emergency stop state controlled by the operator."""
from __future__ import annotations

import math
import os
import signal
import subprocess
import threading
import time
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
        atomic_write_text(STOP_FILE, token + "\n")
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



def _terminate_process_tree(process: subprocess.Popen) -> None:
    """Terminate the managed process and its descendants on supported hosts."""
    if process.poll() is not None:
        return
    if os.name == "posix":
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            process.wait()
            return
        # Waiting only for the group leader is insufficient: a descendant may
        # ignore SIGTERM after its parent exits. Keep checking the process
        # group, reap the leader when possible, then force-kill survivors.
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            process.poll()
            try:
                os.killpg(process.pid, 0)
            except ProcessLookupError:
                break
            except PermissionError:
                # macOS may deny signal-0 probes for a live process group even
                # when the managed child was successfully signalled. Treat the
                # group as still present and continue to the bounded SIGKILL.
                pass
            time.sleep(0.05)
        else:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        process.wait()
        return
    else:
        # taskkill /T is the Windows process-tree mechanism. Fall back to the
        # direct child if taskkill is unavailable or cannot reach the process.
        try:
            killer = subprocess.Popen(
                ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            killer.wait(timeout=3)
            if killer.returncode != 0:
                # A completed taskkill process is not proof that the tree was
                # terminated. Fall back to the managed child when Windows
                # denies or otherwise fails the tree-termination request.
                try:
                    process.terminate()
                except OSError:
                    pass
        except (OSError, subprocess.TimeoutExpired):
            try:
                process.terminate()
            except OSError:
                pass
    try:
        process.wait(timeout=2)
    except subprocess.TimeoutExpired:
        try:
            process.kill()
        except OSError:
            pass
        process.wait()


def run_managed_process(
    command: list[str],
    *,
    timeout: float,
    capture_output: bool = False,
    max_output_bytes: int = 200_000,
) -> dict:
    """Run an argv subprocess with STOP/timeout monitoring and bounded capture."""
    if not isinstance(command, list) or not command or not isinstance(command[0], str) or not command[0] or any(not isinstance(part, str) for part in command):
        raise ValueError("A non-empty argv command is required.")
    if not isinstance(timeout, (int, float)) or isinstance(timeout, bool) or not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("Process timeout must be a positive number of seconds.")
    if not isinstance(max_output_bytes, int) or isinstance(max_output_bytes, bool) or max_output_bytes <= 0:
        raise ValueError("Process output limit must be a positive integer.")
    require_running()
    output = bytearray()
    options = {
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.PIPE if capture_output else subprocess.DEVNULL,
        "stderr": subprocess.STDOUT if capture_output else subprocess.DEVNULL,
        "start_new_session": os.name == "posix",
    }
    if os.name == "nt":
        options["creationflags"] = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    process = subprocess.Popen(command, **options)
    reader = None
    if capture_output:
        def drain() -> None:
            assert process.stdout is not None
            while True:
                chunk = process.stdout.read(8192)
                if not chunk:
                    break
                remaining = max_output_bytes + 1 - len(output)
                if remaining > 0:
                    output.extend(chunk[:remaining])
        reader = threading.Thread(target=drain, daemon=True)
        reader.start()
    started = time.monotonic()
    stopped = False
    timed_out = False
    while process.poll() is None:
        if is_stopped():
            stopped = True
            _terminate_process_tree(process)
            break
        if time.monotonic() - started >= timeout:
            timed_out = True
            _terminate_process_tree(process)
            break
        time.sleep(0.1)
    exit_code = int(process.wait())
    if reader is not None:
        reader.join(timeout=3)
        if process.stdout is not None:
            process.stdout.close()
    truncated = len(output) > max_output_bytes
    return {
        "exit_code": 130 if stopped else 124 if timed_out else exit_code,
        "output": bytes(output[:max_output_bytes]).decode("utf-8", errors="replace"),
        "truncated": truncated,
        "stopped": stopped,
        "timed_out": timed_out,
    }
