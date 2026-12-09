"""Cross-platform, process-safe local file helpers."""
from __future__ import annotations

import contextlib
import errno
import json
import os
import stat
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Iterator

_LOCKS: dict[str, threading.RLock] = {}
_LOCKS_GUARD = threading.Lock()


def _thread_lock(path: Path) -> threading.RLock:
    key = str(path.resolve())
    with _LOCKS_GUARD:
        return _LOCKS.setdefault(key, threading.RLock())


@contextlib.contextmanager
def file_lock(path: Path) -> Iterator[None]:
    """Serialize access across threads and processes on Windows and POSIX."""
    lock_path = path.with_name(path.name + ".lock")
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with _thread_lock(lock_path):
        handle = open(lock_path, "a+b", opener=lambda name, flags: os.open(name, flags, 0o600))
        acquired = False
        try:
            if os.name == "nt":
                import msvcrt
                # Windows byte-range locks can cover a byte beyond EOF. Do not
                # initialize the lock file here: concurrent openers can race while
                # writing/flushing a sentinel before any process owns the lock.
                deadline = time.monotonic() + 30.0
                while True:
                    handle.seek(0)
                    try:
                        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                        break
                    except OSError as exc:
                        lock_conflict = (
                            exc.errno in {errno.EACCES, errno.EAGAIN, errno.EDEADLK}
                            or getattr(exc, "winerror", None) == 33
                        )
                        if not lock_conflict:
                            raise
                        if time.monotonic() >= deadline:
                            raise TimeoutError(f"Timed out waiting for storage lock: {lock_path}") from exc
                        time.sleep(0.05)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            acquired = True
            yield
        finally:
            try:
                if acquired and os.name == "nt":
                    import msvcrt
                    handle.seek(0)
                    msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
                elif acquired:
                    import fcntl
                    fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
            finally:
                handle.close()


def atomic_write_text(path: Path, content: str, mode: int = 0o600) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    temp_path = Path(temp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        if os.name == "posix":
            temp_path.chmod(mode)
        os.replace(temp_path, path)
    finally:
        try:
            temp_path.unlink()
        except FileNotFoundError:
            pass


def read_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default
    except (OSError, ValueError, RecursionError) as exc:
        raise RuntimeError(f"Cannot read {path}: {exc}") from exc


def write_json(path: Path, value: Any) -> None:
    atomic_write_text(path, json.dumps(value, indent=2, ensure_ascii=False) + "\n")


@contextlib.contextmanager
def pin_windows_directory(path: Path):
    """Deny writes and renames of the directory itself during child access."""
    import ctypes
    from ctypes import wintypes

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    open_dir = kernel.CreateFileW
    open_dir.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                         wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE)
    open_dir.restype = wintypes.HANDLE
    close = kernel.CloseHandle
    close.argtypes = (wintypes.HANDLE,)
    close.restype = wintypes.BOOL
    # FILE_LIST_DIRECTORY | FILE_READ_ATTRIBUTES (metadata-only handles do not enforce sharing); share read only; OPEN_EXISTING;
    # BACKUP_SEMANTICS | OPEN_REPARSE_POINT (open the link, not its target).
    handle = open_dir(str(path), 0x81, 1, None, 3, 0x02200000, None)
    if handle == wintypes.HANDLE(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        info = path.lstat()
        if (getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
                or not stat.S_ISDIR(info.st_mode)):
            raise ValueError("Directory cannot be a symbolic link or reparse point.")
        yield
    finally:
        close(handle)
