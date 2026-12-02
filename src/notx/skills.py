"""Local SKILL.md discovery and safe installation foundation.

Skills are instruction documents, not executable plugins. Installing a skill never
runs code from that skill.
"""
from __future__ import annotations

from contextlib import contextmanager
import os
import re
import stat
import shutil
import tempfile
from urllib.parse import urlsplit
from pathlib import Path, PureWindowsPath
from typing import Callable

from .config import CONFIG_DIR
from .safety import supervised, EmergencyStop, require_running, run_managed_process

SKILLS_DIR = CONFIG_DIR / "skills"
MAX_SKILL_FILE_BYTES = 256_000
SKILL_NAME = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")


def _is_link(info: os.stat_result) -> bool:
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def _is_redirected(path: Path) -> bool:
    try:
        return _is_link(path.lstat())
    except FileNotFoundError:
        return False


def _read_skill(path: Path) -> tuple[str, bytes]:
    directory = path.lstat()
    if _is_link(directory) or not stat.S_ISDIR(directory.st_mode):
        raise ValueError("A skill must be a regular directory.")
    name = path.name.casefold()
    if not SKILL_NAME.fullmatch(name):
        raise ValueError("Skill directory name contains unsupported characters.")
    manifest = path / "SKILL.md"
    try:
        before = manifest.lstat()
    except FileNotFoundError:
        raise ValueError("Skill is missing a regular SKILL.md file.") from None
    if _is_link(before) or not stat.S_ISREG(before.st_mode):
        raise ValueError("Skill is missing a regular SKILL.md file.")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(manifest, flags), "rb") as stream:
        actual = os.fstat(stream.fileno())
        current = manifest.lstat()
        current_dir = path.lstat()
        if (not stat.S_ISREG(actual.st_mode) or not os.path.samestat(before, actual)
                or _is_link(current) or not os.path.samestat(current, actual)
                or _is_link(current_dir) or not os.path.samestat(directory, current_dir)):
            raise ValueError("Skill changed while opening SKILL.md.")
        content = stream.read(MAX_SKILL_FILE_BYTES + 1)
    if len(content) > MAX_SKILL_FILE_BYTES:
        raise ValueError("SKILL.md exceeds the 256 KB limit.")
    if not content.decode("utf-8").strip():
        raise ValueError("SKILL.md cannot be empty.")
    return name, content


@contextmanager
def _pin_windows_directory(path: Path):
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
        if _is_link(info) or not stat.S_ISDIR(info.st_mode):
            raise ValueError("Skills directory cannot be a symbolic link or reparse point.")
        yield
    finally:
        close(handle)


def list_skills() -> list[dict[str, str]]:
    if _is_redirected(SKILLS_DIR) or not SKILLS_DIR.exists():
        return []
    try:
        if os.name == "posix":
            with _open_dir(SKILLS_DIR) as fd:
                names = os.listdir(fd)
        else:
            with _pin_windows_directory(SKILLS_DIR):
                names = os.listdir(SKILLS_DIR)
    except (FileNotFoundError, NotADirectoryError):
        return []
    found = []
    for child in sorted(names, key=str.casefold):
        try:
            item = inspect_installed_skill(child)
        except (OSError, ValueError):
            continue
        found.append({"name": item["name"], "path": item["path"],
                      "manifest": str(SKILLS_DIR / child / "SKILL.md")})
    return found


def inspect_skill(path: str | Path) -> dict[str, str]:
    directory = Path(path).expanduser()
    name, content = _read_skill(directory)
    return {"name": name, "path": str(directory),
            "content": content.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")}


def inspect_installed_skill(name: str) -> dict[str, str]:
    if not isinstance(name, str) or not SKILL_NAME.fullmatch(name):
        raise ValueError("Invalid installed skill name.")
    path = SKILLS_DIR / name
    if _is_redirected(SKILLS_DIR) or _is_redirected(path):
        raise PermissionError("Symbolic-link skills are not accepted.")
    root = SKILLS_DIR.lstat()
    if _is_link(root):
        raise PermissionError("Symbolic-link skills are not accepted.")
    if os.name == "nt":
        with _pin_windows_directory(SKILLS_DIR), _pin_windows_directory(path):
            return inspect_skill(path)
    item = inspect_skill(path)
    current = SKILLS_DIR.lstat()
    if _is_link(current) or not os.path.samestat(root, current):
        raise PermissionError("Skills root changed while reading the installed skill.")
    return item


@contextmanager
def _open_dir(path, *, parent=None):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
    try:
        yield fd
    finally:
        os.close(fd)


def install_local_skill(source: str | Path, *, approved: bool = False) -> Path:
    """Install a local skill directory after explicit caller-side approval."""
    require_running()
    if not approved:
        raise PermissionError("Skill installation requires explicit operator approval.")
    name, content = _read_skill(Path(source).expanduser())
    require_running()
    if _is_redirected(SKILLS_DIR):
        raise ValueError("Skills directory cannot be a symbolic link.")
    SKILLS_DIR.mkdir(parents=True, exist_ok=True)
    target = SKILLS_DIR / name
    if target.exists() or _is_redirected(target):
        raise FileExistsError(f"Skill already installed: {name}")
    # Copy only the validated manifest; do not import or execute arbitrary files.
    if os.name == "posix":
        # Pin both directories throughout the write. A renamed skills root
        # must never redirect file creation or error cleanup.
        with _open_dir(SKILLS_DIR) as root:
            os.mkdir(name, mode=0o700, dir_fd=root)
            with _open_dir(name, parent=root) as child:
                fd = os.open("SKILL.md", os.O_CREAT | os.O_EXCL | os.O_WRONLY,
                             0o600, dir_fd=child)
                try:
                    with os.fdopen(fd, "wb") as stream:
                        stream.write(content)
                    if not os.path.samestat(os.fstat(root), SKILLS_DIR.lstat()):
                        raise ValueError("Skills root changed during installation.")
                except Exception:
                    os.unlink("SKILL.md", dir_fd=child)
                    if os.path.samestat(os.fstat(child), os.stat(name, dir_fd=root, follow_symlinks=False)):
                        os.rmdir(name, dir_fd=root)
                    raise
        return target
    with _pin_windows_directory(SKILLS_DIR):
        target.mkdir(mode=0o700)
        with _pin_windows_directory(target):
            with (target / "SKILL.md").open("xb") as stream:
                try:
                    stream.write(content)
                except OSError:
                    stream.close()
                    (target / "SKILL.md").unlink()
                    raise
    return target


def remove_skill(name: str, *, approved: bool = False) -> None:
    require_running()
    if _is_redirected(SKILLS_DIR):
        raise ValueError("Skills directory cannot be a symbolic link.")
    if not approved:
        raise PermissionError("Skill removal requires explicit operator approval.")
    if not isinstance(name, str) or not SKILL_NAME.fullmatch(name):
        raise ValueError("Invalid skill name.")
    target = SKILLS_DIR / name
    if _is_redirected(target) or not target.is_dir():
        raise FileNotFoundError(f"Installed skill not found: {name}")
    if os.name == "posix" and shutil.rmtree.avoids_symlink_attacks:
        with _open_dir(SKILLS_DIR) as root:
            shutil.rmtree(name, dir_fd=root)
    elif os.name == "nt":
        with _pin_windows_directory(SKILLS_DIR):
            if _is_redirected(target):
                raise FileNotFoundError(f"Installed skill not found: {name}")
            shutil.rmtree(target)
    else:
        raise RuntimeError("Safe skill removal unavailable on this platform.")



@supervised
def install_github_skill(
    repository_url: str,
    *,
    subdirectory: str = "",
    approved: bool = False,
    check_grant: Callable[[], None] | None = None,
) -> Path:
    """Clone a public GitHub repository without running its code; copy one SKILL.md."""
    if not approved:
        raise PermissionError("Remote skill installation requires explicit operator approval.")
    require_running()
    if not isinstance(repository_url, str):
        raise ValueError("A GitHub repository URL is required.")
    parsed = urlsplit(repository_url.strip())
    if (
        parsed.scheme != "https"
        or parsed.hostname != "github.com"
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("Only public HTTPS GitHub repository URLs are supported.")
    parts = [part for part in parsed.path.strip("/").split("/") if part]
    if (len(parts) != 2 or any(not re.fullmatch(r"[A-Za-z0-9_.-]+", part) for part in parts)
            or parts[0] in (".", "..") or parts[1].removesuffix(".git") in ("", ".", "..")):
        raise ValueError("Use a GitHub URL in the form https://github.com/owner/repository.")
    if subdirectory:
        relative = Path(subdirectory)
        if (relative.is_absolute() or PureWindowsPath(subdirectory).anchor or "\\" in subdirectory
                or any(part == ".." for part in relative.parts)):
            raise ValueError("Skill subdirectory must be a safe repository-relative path.")
    with tempfile.TemporaryDirectory(prefix="notx-skill-") as temporary:
        checkout = Path(temporary) / parts[1].removesuffix(".git")
        result = run_managed_process(
            [
                "git", "-c", "credential.helper=", "clone",
                "--depth", "1", "--no-tags", "--filter=blob:none",
                "--no-recurse-submodules", repository_url.strip(), str(checkout),
            ],
            timeout=120,
        )
        if result["stopped"]:
            raise EmergencyStop("GitHub skill download was terminated by the NotX emergency STOP.")
        if result["timed_out"]:
            raise RuntimeError("GitHub skill download timed out after 120 seconds.")
        if result["exit_code"]:
            raise RuntimeError("GitHub skill download failed. Check the repository URL and network connection.")
        require_running()
        if _is_redirected(checkout):
            raise ValueError("Skill checkout cannot be a symbolic link.")
        source = checkout / subdirectory if subdirectory else checkout
        resolved_source = source.resolve()
        try:
            resolved_source.relative_to(checkout.resolve())
        except ValueError:
            raise ValueError("Skill subdirectory cannot escape the cloned repository; symbolic links are not allowed.") from None
        cursor = checkout
        for part in Path(subdirectory).parts:
            cursor = cursor / part
            if _is_redirected(cursor):
                raise ValueError("Skill subdirectory cannot contain symbolic links.")
        if check_grant is not None:
            check_grant()
        installed = install_local_skill(source, approved=True)
        require_running()
        return installed
