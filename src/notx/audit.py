"""Best-effort JSONL audit logging with a fixed vocabulary."""
from __future__ import annotations

import json
import logging
import os
import stat
import threading
import time
from datetime import datetime, timezone
from typing import Any

from .config import CONFIG_DIR
from .storage import file_lock

LOG_DIR = CONFIG_DIR / "logs"
LOG_FILE = LOG_DIR / "events.jsonl"
MAX_LOG_BYTES = 2_000_000
_EVENTS = {
    "objective.started", "objective.completed", "objective.limited", "objective.failed",
    "tool.completed", "tool.failed", "tool.denied",
}
_LABELS = {
    "component": {"agent", "tool_runtime"},
    "status": {"running", "text_only", "completed", "tool_call_limit", "tool_round_limit",
               "success", "error", "denied"},
    "error_type": {"RuntimeError", "ValueError", "TypeError", "OSError", "PermissionError",
                   "FileNotFoundError", "FileExistsError", "TimeoutError", "EmergencyStop", "ObjectiveDeadline",
                   "ToolDenied", "UnicodeDecodeError"},
    "tool_name": {"list_directory", "read_text_file", "write_text_file", "run_terminal_command",
                  "inspect_environment", "install_dependency", "list_installed_skills",
                  "read_installed_skill", "install_github_skill", "list_android_devices",
                  "android_device_info", "android_tap"},
}
_COUNTERS = {"duration_ms", "round", "call_count"}
_LOG = logging.getLogger(__name__)
_WARNING_LOCK = threading.Lock()
_last_warning = float("-inf")


def _warn() -> None:
    global _last_warning
    with _WARNING_LOCK:
        now = time.monotonic()
        if now - _last_warning < 60:
            return
        _last_warning = now
    try:
        _LOG.warning("NotX audit write failed; check local log permissions and disk space.")
    except Exception:
        pass  # A broken logging handler must not fail the objective either.


def _append(encoded: bytes) -> None:
    if len(encoded) > MAX_LOG_BYTES:
        raise ValueError("Audit record exceeds the log limit.")
    LOG_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
    with file_lock(LOG_FILE):
        try:
            existing = LOG_FILE.lstat()
        except FileNotFoundError:
            existing = None
        if existing is not None and not stat.S_ISREG(existing.st_mode):
            raise OSError("Audit path must be a regular file.")
        if existing is not None and existing.st_size + len(encoded) > MAX_LOG_BYTES:
            if os.name == "posix":
                LOG_FILE.chmod(0o600)
            os.replace(LOG_FILE, LOG_FILE.with_suffix(".jsonl.1"))
        fd = os.open(LOG_FILE, os.O_WRONLY | os.O_APPEND | os.O_CREAT
                     | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
                     | getattr(os, "O_NONBLOCK", 0), 0o600)
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode):
                raise OSError("Audit path must be a regular file.")
            if os.name == "posix":
                os.fchmod(fd, 0o600)
            pending = memoryview(encoded)
            try:
                while pending:
                    written = os.write(fd, pending)
                    if not written:
                        raise OSError("Audit write made no progress.")
                    pending = pending[written:]
            except OSError:
                os.ftruncate(fd, info.st_size)
                raise
        finally:
            os.close(fd)


def log_event(event: str, **fields: Any) -> None:
    """Record bounded counters and known labels only, even for mislabelled caller data."""
    try:
        if type(event) is not str or event not in _EVENTS:
            return
        record: dict[str, Any] = {"timestamp": datetime.now(timezone.utc).isoformat(), "event": event}
        for key, value in fields.items():
            if key in _COUNTERS and type(value) is int and 0 <= value <= 2**63 - 1:
                record[key] = value
            elif type(value) is str and value in _LABELS.get(key, ()):
                record[key] = value
        _append((json.dumps(record, separators=(",", ":")) + "\n").encode("utf-8"))
    except Exception:
        _warn()
