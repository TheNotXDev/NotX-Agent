"""Manage explicit local GGUF copies. Never download models or start a server."""
from __future__ import annotations

from contextlib import contextmanager
import hashlib
import os
from pathlib import Path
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
    with _directory() as (path, options), source.open("rb") as src:
        info = os.fstat(src.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size < 24:
            raise ValueError("Invalid GGUF model file.")
        if shutil.disk_usage(config.CONFIG_DIR).free < info.st_size + 256 * 1024 * 1024:
            raise OSError("Insufficient space for a local model copy and 256 MiB reserve.")
        header = src.read(24)
        if header[:4] != b"GGUF" or int.from_bytes(header[4:8], "little") not in (2, 3):
            raise ValueError("Only GGUF versions 2 and 3 are supported.")
        src.seek(0)
        tmp = path(".import-" + secrets.token_hex(16))
        fd = os.open(tmp, os.O_EXCL | os.O_CREAT | os.O_WRONLY | getattr(os, "O_BINARY", 0), 0o600, **options)
        try:
            checksum = hashlib.sha256()
            with os.fdopen(fd, "wb") as out:
                while data := src.read(1024 * 1024):
                    require_running()
                    if out.tell() + len(data) > info.st_size:
                        raise ValueError("Model changed during import.")
                    checksum.update(data)
                    out.write(data)
                out.flush()
                os.fsync(out.fileno())
            if checksum.hexdigest() != digest:
                raise ValueError("Model SHA-256 mismatch.")
            require_running()
            if os.name == "nt":
                # Windows rename refuses an existing destination. Unlike CreateHardLinkW
                # this moves the verified file without creating a second link.
                os.rename(tmp, path(filename))
                tmp = None
            else:
                os.link(tmp, path(filename), src_dir_fd=options["dir_fd"], dst_dir_fd=options["dir_fd"])
        finally:
            if tmp is not None:
                os.unlink(tmp, **options)
    return {"path": str(config.CONFIG_DIR / "models" / filename), "sha256": digest, "bytes": info.st_size}


@supervised
def remove_model(digest):
    filename = _filename(digest)
    require_running()
    if not request_approval(f"Delete the NotX model copy {filename}", "high", config=config.load_config()):
        raise PermissionError("Model removal was not approved.")
    with _directory() as (path, options):
        require_running()
        os.unlink(path(filename), **options)
