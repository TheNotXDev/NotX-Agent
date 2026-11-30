"""Local SKILL.md discovery and safe installation foundation.

Skills are instruction documents, not executable plugins. Installing a skill never
runs code from that skill.
"""
from __future__ import annotations

import re
import shutil
import tempfile
from pathlib import Path

from .config import CONFIG_DIR

SKILLS_DIR = CONFIG_DIR / "skills"
MAX_SKILL_FILE_BYTES = 256_000
SKILL_NAME = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")


def _valid_skill_dir(path: Path) -> tuple[str, Path]:
    if path.is_symlink() or not path.is_dir():
        raise ValueError("A skill must be a regular directory.")
    manifest = path / "SKILL.md"
    if manifest.is_symlink() or not manifest.is_file():
        raise ValueError("Skill is missing a regular SKILL.md file.")
    if manifest.stat().st_size > MAX_SKILL_FILE_BYTES:
        raise ValueError("SKILL.md exceeds the 256 KB limit.")
    name = path.name.casefold()
    if not SKILL_NAME.fullmatch(name):
        raise ValueError("Skill directory name contains unsupported characters.")
    text = manifest.read_text(encoding="utf-8")
    if not text.strip():
        raise ValueError("SKILL.md cannot be empty.")
    return name, manifest


def list_skills() -> list[dict[str, str]]:
    if not SKILLS_DIR.exists():
        return []
    found = []
    for child in sorted(SKILLS_DIR.iterdir(), key=lambda p: p.name.casefold()):
        try:
            name, manifest = _valid_skill_dir(child)
        except (OSError, ValueError, UnicodeError):
            continue
        found.append({"name": name, "path": str(child), "manifest": str(manifest)})
    return found


def inspect_skill(path: str | Path) -> dict[str, str]:
    name, manifest = _valid_skill_dir(Path(path).expanduser())
    return {"name": name, "path": str(manifest.parent), "content": manifest.read_text(encoding="utf-8")}


def install_local_skill(source: str | Path, *, approved: bool = False) -> Path:
    """Install a local skill directory after explicit caller-side approval."""
    if not approved:
        raise PermissionError("Skill installation requires explicit operator approval.")
    original_source = Path(source).expanduser()
    if original_source.is_symlink():
        raise ValueError("Skill source cannot be a symbolic link.")
    source_path = original_source.resolve()
    name, _ = _valid_skill_dir(source_path)
    if SKILLS_DIR.is_symlink():
        raise ValueError("Skills directory cannot be a symbolic link.")
    SKILLS_DIR.mkdir(parents=True, exist_ok=True)
    target = SKILLS_DIR / name
    if target.exists():
        raise FileExistsError(f"Skill already installed: {name}")
    # Copy only the validated manifest; do not import or execute arbitrary files.
    target.mkdir(mode=0o700)
    try:
        shutil.copyfile(source_path / "SKILL.md", target / "SKILL.md")
    except Exception:
        shutil.rmtree(target, ignore_errors=True)
        raise
    return target


def remove_skill(name: str, *, approved: bool = False) -> None:
    if SKILLS_DIR.is_symlink():
        raise ValueError("Skills directory cannot be a symbolic link.")
    if not approved:
        raise PermissionError("Skill removal requires explicit operator approval.")
    if not isinstance(name, str) or not SKILL_NAME.fullmatch(name):
        raise ValueError("Invalid skill name.")
    target = SKILLS_DIR / name
    if target.is_symlink() or not target.is_dir():
        raise FileNotFoundError(f"Installed skill not found: {name}")
    shutil.rmtree(target)
