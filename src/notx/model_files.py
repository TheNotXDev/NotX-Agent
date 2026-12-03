"""Manage explicit local GGUF copies. Never download models or start a server."""
from __future__ import annotations

from contextlib import contextmanager
import hashlib
import os
from pathlib import Path
import platform
import re
import secrets
import shutil
import stat

from . import config
from .approvals import request_approval
from .safety import require_running, supervised
from .storage import pin_windows_directory


@contextmanager
def _directory():
    root = config.CONFIG_DIR / "models"
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    if os.name == "nt":
        with pin_windows_directory(root):
            yield lambda name: root / name, {}
    else:
        fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            yield lambda name: name, {"dir_fd": fd}
        finally:
            os.close(fd)


def _filename(digest):
    if not re.fullmatch(r"[a-f0-9]{64}", digest):
        raise ValueError("A lowercase SHA-256 digest is required.")
    return digest + ".gguf"


@contextmanager
def _windows_candidate(target):
    """Exclusively create; Windows deletes the file on close until committed."""
    import ctypes
    import msvcrt
    from ctypes import wintypes

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    create = kernel.CreateFileW
    create.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
                       wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE)
    create.restype = wintypes.HANDLE
    dispose = kernel.SetFileInformationByHandle
    dispose.argtypes = (wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD)
    dispose.restype = wintypes.BOOL
    close = kernel.CloseHandle
    close.argtypes = (wintypes.HANDLE,)
    close.restype = wintypes.BOOL
    # GENERIC_WRITE | DELETE, no shared access, CREATE_NEW. The pinned parent
    # cannot be renamed; no rename of the child into that directory is needed.
    handle = create(str(target), 0x40010000, 0, None, 1, 0x80, None)
    if handle == wintypes.HANDLE(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())

    def set_delete(value):
        flag = ctypes.c_ubyte(value)
        if not dispose(handle, 4, ctypes.byref(flag), ctypes.sizeof(flag)):  # FileDispositionInfo
            raise ctypes.WinError(ctypes.get_last_error())

    try:
        set_delete(True)
        fd = msvcrt.open_osfhandle(handle, os.O_BINARY | os.O_WRONLY)
    except BaseException:
        close(handle)
        raise
    with os.fdopen(fd, "wb") as out:
        yield out
        set_delete(False)


@contextmanager
def _candidate(path, options, filename):
    if os.name == "nt":
        with _windows_candidate(path(filename)) as out:
            yield out
        return
    tmp = path(".import-" + secrets.token_hex(16))
    fd = os.open(tmp, os.O_EXCL | os.O_CREAT | os.O_WRONLY, 0o600, **options)
    try:
        with os.fdopen(fd, "wb") as out:
            yield out
        os.link(tmp, path(filename), src_dir_fd=options["dir_fd"], dst_dir_fd=options["dir_fd"])
    finally:
        os.unlink(tmp, **options)


def _available_memory():
    """Host estimate only. May exceed a process or container's actual limit."""
    try:
        pages = os.sysconf("SC_AVPHYS_PAGES")
        size = os.sysconf("SC_PAGE_SIZE")
        return pages * size if pages >= 0 and size > 0 else None
    except (AttributeError, OSError, ValueError):
        return None


@contextmanager
def _model_source(source):
    initial = source.lstat()
    if not stat.S_ISREG(initial.st_mode) or getattr(initial, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError("Choose a regular local GGUF file.")
    flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(source, flags), "rb") as stream:
        info = os.fstat(stream.fileno())
        if not os.path.samestat(initial, info) or not stat.S_ISREG(info.st_mode):
            raise ValueError("Model file changed during access.")
        header = stream.read(24)
        version = int.from_bytes(header[4:8], "little")
        if len(header) != 24 or header[:4] != b"GGUF" or version not in (2, 3):
            raise ValueError("Expected a GGUF v2 or v3 header.")
        stream.seek(0)
        yield stream, info.st_size, version


def inspect_model(source: Path) -> dict:
    """Report observed resources without installing, loading or accepting a model."""
    require_running()
    with _model_source(source) as (_, size, version):
        parent = config.CONFIG_DIR / "models"
        while not parent.exists() and parent != parent.parent:
            parent = parent.parent
        free = shutil.disk_usage(parent).free
        ram = _available_memory()
        return {"version": version, "file_bytes": size, "architecture": platform.machine(),
                "logical_cpus": os.cpu_count(), "available_ram_bytes": ram,
                "ram_exceeds_file_size": None if ram is None else ram > size,
                "free_storage_bytes": free, "space_for_copy": free >= size + 256 * 1024 * 1024,
                "inference_verified": False}


@supervised
def import_model(source: Path, digest: str, license_reference: str):
    filename = _filename(digest)
    if not license_reference.strip():
        raise ValueError("A license reference is required.")
    if not source.is_file() or source.is_symlink():
        raise ValueError("Choose a regular local GGUF file.")
    require_running()
    if not request_approval(f"Copy local model {source} into NotX storage, SHA-256 {digest}, "
                            f"operator-supplied license: {license_reference}", "high", config=config.load_config()):
        raise PermissionError("Model import was not approved.")
    require_running()
    with _directory() as (path, options), _model_source(source) as (src, size, _):
        if shutil.disk_usage(config.CONFIG_DIR).free < size + 256 * 1024 * 1024:
            raise OSError("Insufficient space for a local model copy and 256 MiB reserve.")
        with _candidate(path, options, filename) as out:
            checksum = hashlib.sha256()
            while data := src.read(1024 * 1024):
                require_running()
                if out.tell() + len(data) > size:
                    raise ValueError("Model changed during import.")
                checksum.update(data)
                out.write(data)
            if out.tell() != size:
                raise ValueError("Model changed during import.")
            if checksum.hexdigest() != digest:
                raise ValueError("Model SHA-256 mismatch.")
            out.flush()
            os.fsync(out.fileno())
            require_running()
    return {"path": str(config.CONFIG_DIR / "models" / filename), "sha256": digest, "bytes": size}


@supervised
def remove_model(digest):
    filename = _filename(digest)
    require_running()
    if not request_approval(f"Delete the NotX model copy {filename}", "high", config=config.load_config()):
        raise PermissionError("Model removal was not approved.")
    with _directory() as (path, options):
        require_running()
        os.unlink(path(filename), **options)
