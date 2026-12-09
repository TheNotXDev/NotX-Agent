"""Persistent emergency stop state controlled by the operator."""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from time import monotonic as _clock
from functools import wraps
import math
import os
import signal
import subprocess
import time
import uuid
import threading

from .config import CONFIG_DIR
from .storage import atomic_write_text, file_lock

STOP_FILE = CONFIG_DIR / "STOP"


_outside_operation = object()
_epoch = ContextVar("notx_stop_epoch", default=_outside_operation)
_active_objective_id = ContextVar("notx_active_objective_id", default=None)
_cancelled_objectives: set[str] = set()
_cancel_lock = threading.Lock()


def _last_resume():
    try:
        return STOP_FILE.with_name("STOP.resumed").read_bytes()
    except FileNotFoundError:
        return None


def is_stopped() -> bool:
    epoch = _epoch.get()
    return STOP_FILE.exists() or (epoch is not _outside_operation and epoch != _last_resume())


def supervised(operation):
    """A resume permits new operations; it cannot revive an interrupted one."""
    @wraps(operation)
    def wrapped(*args, **kwargs):
        if _epoch.get() is not _outside_operation:
            return operation(*args, **kwargs)
        token = _epoch.set(_last_resume())
        try:
            return operation(*args, **kwargs)
        finally:
            _epoch.reset(token)
    return wrapped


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
            STOP_FILE.replace(STOP_FILE.with_name("STOP.resumed"))
        except FileNotFoundError:
            return False
        return True


class EmergencyStop(RuntimeError):
    """Latched interruption of the current operation."""


class ObjectiveDeadline(RuntimeError):
    """The current objective exhausted its wall-clock budget."""


class ObjectiveCancelled(RuntimeError):
    """The operator requested cancellation of this objective."""


def current_objective_id() -> str | None:
    """Return the run ID bound to this execution context, if any."""
    return _active_objective_id.get()


def clear_objective_cancel(run_id: str) -> None:
    with _cancel_lock:
        _cancelled_objectives.discard(run_id)


@contextmanager
def objective_scope(run_id: str):
    if not isinstance(run_id, str) or not run_id or len(run_id) > 64:
        raise ValueError("A valid objective run ID is required.")
    token = _active_objective_id.set(run_id)
    try:
        yield
    finally:
        clear_objective_cancel(run_id)
        _active_objective_id.reset(token)


def request_objective_cancel(run_id: str) -> bool:
    if not isinstance(run_id, str) or not run_id or len(run_id) > 64:
        raise ValueError("A valid objective run ID is required.")
    with _cancel_lock:
        _cancelled_objectives.add(run_id)
    return True


_deadline: ContextVar[float | None] = ContextVar("notx_objective_deadline", default=None)


@contextmanager
def objective_deadline(seconds: float):
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError("Objective duration must be finite and positive.")
    end = _clock() + seconds
    outer = _deadline.get()
    token = _deadline.set(end if outer is None else min(outer, end))
    try:
        yield
    finally:
        _deadline.reset(token)


def _check_deadline() -> None:
    end = _deadline.get()
    if end is not None and _clock() >= end:
        raise ObjectiveDeadline("Objective time limit reached; completion was not verified.")


def remaining_objective_seconds() -> float | None:
    """Return the active objective budget for bounding an in-flight provider request."""
    end = _deadline.get()
    if end is None:
        return None
    remaining = end - _clock()
    if remaining <= 0:
        raise ObjectiveDeadline("Objective time limit reached; completion was not verified.")
    return remaining


def require_running() -> None:
    if is_stopped():
        raise EmergencyStop("NotX is stopped. Run 'notx resume' and confirm twice.")
    run_id = _active_objective_id.get()
    if run_id is not None:
        with _cancel_lock:
            if run_id in _cancelled_objectives:
                raise ObjectiveCancelled("Objective cancellation requested.")
    _check_deadline()



def _terminate_process_tree(process: subprocess.Popen, *, foreground: int | None = None) -> None:
    """Terminate the managed process and its descendants on supported hosts."""
    if getattr(process, "terminate_job", None) is not None:
        process.terminate_job()
        return
    if os.name == "posix":
        groups = {process.pid}
        if foreground and foreground > 0 and foreground != os.getpgrp():
            groups.add(foreground)
        for group in groups.copy():
            try:
                os.killpg(group, signal.SIGTERM)
            except ProcessLookupError:
                groups.remove(group)
        deadline = time.monotonic() + 2
        while groups and time.monotonic() < deadline:
            process.poll()
            for group in groups.copy():
                try:
                    os.killpg(group, 0)
                except ProcessLookupError:
                    groups.remove(group)
                except PermissionError:
                    pass  # macOS can deny the existence probe for a live group.
            if groups:
                time.sleep(0.05)
        for group in groups:
            try:
                os.killpg(group, signal.SIGKILL)
            except ProcessLookupError:
                pass
        process.wait()
        return
    else:
        # taskkill /T is the Windows process-tree mechanism. Fall back to the
        # direct child if taskkill is unavailable or cannot reach the process.
        try:
            if process.poll() is not None:
                return
            subprocess.run(
                ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, check=True, timeout=3,
            )
        except (OSError, subprocess.SubprocessError):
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


def _read_available(pipe) -> bytes | None:
    """Read available bytes, returning None for no data yet and b'' for EOF."""
    if os.name == "nt":
        # Python 3.11 cannot set anonymous Windows pipes to nonblocking mode.
        import ctypes
        import msvcrt
        from ctypes import wintypes
        count = wintypes.DWORD()
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        if not kernel.PeekNamedPipe(wintypes.HANDLE(msvcrt.get_osfhandle(pipe.fileno())),
                                    None, 0, None, ctypes.byref(count), None):
            error = ctypes.get_last_error()
            if error in (109, 232, 233):  # broken, closing or disconnected pipe
                return b""
            raise ctypes.WinError(error)
        if not count.value:
            return None
        return os.read(pipe.fileno(), min(count.value, 65536))
    try:
        return os.read(pipe.fileno(), 65536)
    except BlockingIOError:
        return None


@contextmanager
def managed_child(command, **options):
    if os.name == "nt":
        from .windows_job import contained_child
        with contained_child(command, options) as process:
            yield process
    else:
        yield subprocess.Popen(command, **options)


@supervised
def run_managed_process(
    command: list[str],
    *,
    timeout: float,
    capture_output: bool = False,
    cwd: str | os.PathLike | None = None,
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
    with managed_child(command, cwd=cwd, **options) as process:
        return _monitor(process, timeout, max_output_bytes, output)


def _monitor(process, timeout, max_output_bytes, output):
    deadline = time.monotonic() + timeout
    stopped = timed_out = False
    pipe = process.stdout
    try:
        if pipe is not None and os.name == "posix":
            os.set_blocking(pipe.fileno(), False)
        while True:
            if is_stopped():
                stopped = True
                _terminate_process_tree(process)
                break
            run_id = _active_objective_id.get()
            if run_id is not None:
                with _cancel_lock:
                    if run_id in _cancelled_objectives:
                        raise ObjectiveCancelled("Objective cancellation requested.")
            _check_deadline()
            if time.monotonic() >= deadline:
                timed_out = True
                _terminate_process_tree(process)
                break
            if pipe is not None:
                chunk = _read_available(pipe)
                if chunk:
                    remaining = max_output_bytes + 1 - len(output)
                    output.extend(chunk[:remaining])
                    continue
                if chunk == b"":
                    pipe.close()
                    pipe = None
            if process.poll() is not None and pipe is None:
                break
            time.sleep(0.02)
    except BaseException:
        _terminate_process_tree(process)
        raise
    finally:
        if pipe is not None:
            pipe.close()
    exit_code = int(process.wait())
    if not stopped and is_stopped():
        stopped = True
        _terminate_process_tree(process)
    truncated = len(output) > max_output_bytes
    return {
        "exit_code": 130 if stopped else 124 if timed_out else exit_code,
        "output": bytes(output[:max_output_bytes]).decode("utf-8", errors="replace"),
        "truncated": truncated,
        "stopped": stopped,
        "timed_out": timed_out,
    }
