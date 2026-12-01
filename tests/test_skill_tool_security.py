"""Security regression tests for the installed-skill objective tool."""
import pytest


def test_read_installed_skill_rejects_path_traversal(monkeypatch, tmp_path):
    from notx import tool_runtime

    monkeypatch.setattr(tool_runtime, "load_config", lambda: {"access": {"mode": "full"}})
    monkeypatch.setattr(tool_runtime, "require_running", lambda: None)
    monkeypatch.setattr("notx.skills.SKILLS_DIR", tmp_path / "skills")
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "SKILL.md").write_text("must not be read", encoding="utf-8")

    with pytest.raises(ValueError, match="Invalid installed skill name"):
        tool_runtime.execute_tool("read_installed_skill", {"name": "../outside"})


def test_read_installed_skill_rejects_symlink(tmp_path, monkeypatch):
    from notx import tool_runtime
    from notx.skills import SKILL_NAME

    skills_dir = tmp_path / "skills"
    skills_dir.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "SKILL.md").write_text("must not be read", encoding="utf-8")
    link = skills_dir / "linked"
    try:
        link.symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("Symlinks are unavailable on this platform")

    monkeypatch.setattr(tool_runtime, "load_config", lambda: {"access": {"mode": "full"}})
    monkeypatch.setattr(tool_runtime, "require_running", lambda: None)
    monkeypatch.setattr("notx.skills.SKILLS_DIR", skills_dir)

    with pytest.raises(PermissionError, match="Symbolic-link"):
        tool_runtime.execute_tool("read_installed_skill", {"name": "linked"})
