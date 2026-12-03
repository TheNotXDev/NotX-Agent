"""Confirmed terminal command execution with access checks and stop monitoring."""
from __future__ import annotations

import math
import os
import signal
from contextlib import ExitStack
import time

from .access import ToolDenied, tool_is_allowed
from .config import load_config
from .safety import supervised, _terminate_process_tree, is_stopped, require_running, run_managed_process, managed_child


@supervised
def run_command(command: list[str], *, confirmed: bool = False, timeout: float = 300) -> int:
    require_running()
    if confirmed is not True:
        raise PermissionError("Terminal commands require explicit operator confirmation.")
    if not isinstance(command, list) or not command or not isinstance(command[0], str) or not command[0] or any(
        not isinstance(part, str) for part in command
    ):
        raise ValueError("Command must be a list with a non-empty executable and string arguments.")
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("Command timeout must be a finite positive number of seconds.")
    if not tool_is_allowed(load_config(), "terminal"):
        raise ToolDenied("Terminal access is not authorized by the current access profile.")
    if is_stopped():
        raise RuntimeError("NotX is stopped; terminal execution is blocked.")
    tty_fd = None
    parent_group = None
    if os.name == "posix":
        try:
            tty_fd = os.open("/dev/tty", os.O_RDWR | os.O_NOCTTY)
            parent_group = os.getpgrp()
            if os.tcgetpgrp(tty_fd) != parent_group:
                os.close(tty_fd)
                tty_fd = None
        except OSError:
            if tty_fd is not None:
                os.close(tty_fd)
            tty_fd = None

    with ExitStack() as children:
        return _run_foreground(command, timeout, tty_fd, parent_group, children)


def _run_foreground(command, timeout, tty_fd, parent_group, children):
    try:
        # A separate process group keeps stop signals contained, while remaining
        # in the same session preserves the controlling terminal.
        options = {"process_group": 0} if os.name == "posix" else {}
        process = children.enter_context(managed_child(command, **options))
        handed_over = False
        try:
            if tty_fd is not None:
                try:
                    _set_foreground(tty_fd, process.pid)
                    handed_over = True
                    # A fast reader may have stopped on SIGTTIN before handover.
                    os.killpg(process.pid, signal.SIGCONT)
                except ProcessLookupError:
                    # A short-lived command can exit before the handover.
                    pass
            started = time.monotonic()
            while process.poll() is None:
                if is_stopped():
                    _terminate(process, tty_fd if handed_over else None)
                    return 130
                if time.monotonic() - started >= timeout:
                    _terminate(process, tty_fd if handed_over else None)
                    return 124
                if tty_fd is not None:
                    waited, status = os.waitpid(process.pid, os.WNOHANG | os.WUNTRACED)
                    if waited and os.WIFSTOPPED(status):
                        stop_signal = os.WSTOPSIG(status)
                        if handed_over:
                            _set_foreground(tty_fd, parent_group)
                            handed_over = False
                        if parent_group == os.getsid(0):
                            # No parent shell can manage this session's job.
                            _terminate(process)
                            return -stop_signal
                        os.kill(os.getpid(), signal.SIGSTOP)
                        if is_stopped():
                            _terminate(process)
                            return 130
                        if os.tcgetpgrp(tty_fd) == parent_group:
                            try:
                                _set_foreground(tty_fd, process.pid)
                                handed_over = True
                            except ProcessLookupError:
                                pass
                        try:
                            os.killpg(process.pid, signal.SIGCONT)
                        except ProcessLookupError:
                            pass
                    elif waited:
                        process.returncode = os.waitstatus_to_exitcode(status)
                        break
                time.sleep(0.2)
            code = int(process.returncode or 0)
            if is_stopped():
                _terminate(process, tty_fd if handed_over else None)
                return 130
            return 128 - code if code < 0 and os.name == "posix" else code
        except BaseException:
            _terminate(process, tty_fd if handed_over else None)
            raise
        finally:
            if handed_over:
                _set_foreground(tty_fd, parent_group)
    finally:
        if tty_fd is not None:
            os.close(tty_fd)


def _set_foreground(tty_fd: int, group: int) -> None:
    # Restoring from a background group would otherwise stop the parent.
    old_mask = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGTTOU})
    try:
        os.tcsetpgrp(tty_fd, group)
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, old_mask)


def _terminate(process, tty_fd=None):
    foreground = None
    if tty_fd is not None:
        try:
            foreground = os.tcgetpgrp(tty_fd)
        except OSError:
            pass
    _terminate_process_tree(process, foreground=foreground)


def run_command_capture(
    command: list[str],
    *,
    confirmed: bool = False,
    timeout: int = 60,
    max_output_bytes: int = 200_000,
    cwd: str | os.PathLike | None = None,
) -> dict:
    """Run an explicitly approved argv command, monitor stop/timeout, and bound returned output."""
    require_running()
    if confirmed is not True:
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
        raise ToolDenied("Terminal access is not authorized by the current access profile.")
    require_running()
    return run_managed_process(
        command, cwd=cwd, capture_output=True, timeout=timeout,
        max_output_bytes=max_output_bytes,
    )
