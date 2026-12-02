from pathlib import Path

import pytest

from notx import skills


def test_list_skills_does_not_follow_symlinked_skills_root(tmp_path: Path, monkeypatch):
    external_root = tmp_path / "external-skills"
    external_skill = external_root / "outside-skill"
    external_skill.mkdir(parents=True)
    (external_skill / "SKILL.md").write_text("# External skill\n", encoding="utf-8")

    skills_root = tmp_path / "skills"
    try:
        skills_root.symlink_to(external_root, target_is_directory=True)
    except (NotImplementedError, OSError) as exc:
        pytest.skip(f"directory symlinks are unavailable: {exc}")

    monkeypatch.setattr(skills, "SKILLS_DIR", skills_root)

    assert skills.list_skills() == []
