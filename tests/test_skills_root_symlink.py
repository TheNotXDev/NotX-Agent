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


def _link(link, target, *, directory=False):
    try:
        link.symlink_to(target, target_is_directory=directory)
    except (NotImplementedError, OSError) as exc:
        pytest.skip(f"symlinks unavailable: {exc}")


def test_linked_child_and_manifest_rejected(tmp_path, monkeypatch):
    root = tmp_path / "skills"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    original = outside / "SKILL.md"
    original.write_text("# Original", encoding="utf-8")
    child = root / "linked"
    _link(child, outside, directory=True)
    bad = root / "badmanifest"
    bad.mkdir()
    _link(bad / "SKILL.md", original)
    monkeypatch.setattr(skills, "SKILLS_DIR", root)

    assert skills.list_skills() == []
    with pytest.raises(ValueError):
        skills.inspect_skill(child)
    with pytest.raises(ValueError):
        skills.inspect_skill(bad)
    with pytest.raises(ValueError):
        skills.install_local_skill(child, approved=True)
    with pytest.raises(FileNotFoundError):
        skills.remove_skill("linked", approved=True)
    assert original.read_text(encoding="utf-8") == "# Original"


def test_redirected_root_rejected_for_read_install_and_remove(tmp_path, monkeypatch):
    outside = tmp_path / "outside"
    child = outside / "demo"
    child.mkdir(parents=True)
    (child / "SKILL.md").write_text("# Demo", encoding="utf-8")
    root = tmp_path / "skills"
    _link(root, outside, directory=True)
    monkeypatch.setattr(skills, "SKILLS_DIR", root)

    with pytest.raises(PermissionError, match="Symbolic-link"):
        skills.inspect_installed_skill("demo")
    with pytest.raises(ValueError, match="symbolic link"):
        skills.install_local_skill(child, approved=True)
    with pytest.raises(ValueError, match="symbolic link"):
        skills.remove_skill("demo", approved=True)
    assert child.is_dir()


def test_manifest_swapped_at_open_is_rejected(tmp_path, monkeypatch):
    source = tmp_path / "demo"
    source.mkdir()
    manifest = source / "SKILL.md"
    manifest.write_text("# Safe", encoding="utf-8")
    outside = tmp_path / "private.txt"
    outside.write_text("private", encoding="utf-8")
    link = tmp_path / "link"
    _link(link, outside)
    monkeypatch.setattr(skills, "SKILLS_DIR", tmp_path / "installed")
    open_file = skills.os.open

    def swap(path, flags, *args, **kwargs):
        if path == manifest:
            link.replace(manifest)
        return open_file(path, flags, *args, **kwargs)

    monkeypatch.setattr(skills.os, "open", swap)
    with pytest.raises((ValueError, OSError)):
        skills.install_local_skill(source, approved=True)
    assert not skills.SKILLS_DIR.exists()


@pytest.mark.parametrize("subdirectory", ["../outside", "nested/../../outside", "C:outside", "/outside", r"nested\..\outside"])
def test_remote_rejects_traversal_before_clone(monkeypatch, subdirectory):
    monkeypatch.setattr(skills, "run_managed_process", lambda *a, **k: pytest.fail("must not clone"))
    with pytest.raises(ValueError, match="repository-relative"):
        skills.install_github_skill("https://github.com/example/demo", subdirectory=subdirectory, approved=True)


def test_regular_skill_round_trip(tmp_path, monkeypatch):
    source = tmp_path / "demo"
    source.mkdir()
    (source / "SKILL.md").write_bytes(b"# Demo\r\n")
    (source / "unused.py").write_text("# not installed", encoding="utf-8")
    monkeypatch.setattr(skills, "SKILLS_DIR", tmp_path / "installed")
    target = skills.install_local_skill(source, approved=True)
    assert [item["name"] for item in skills.list_skills()] == ["demo"]
    assert skills.inspect_installed_skill("demo")["content"] == "# Demo\n"
    assert [item.name for item in target.iterdir()] == ["SKILL.md"]
    skills.remove_skill("demo", approved=True)
    assert skills.list_skills() == []


@pytest.mark.skipif(skills.os.name != "posix", reason="POSIX directory handles")
def test_install_keeps_writes_in_the_opened_root(tmp_path, monkeypatch):
    root = tmp_path / "installed"
    outside = tmp_path / "outside"
    source = tmp_path / "demo"
    for path in (root, outside, source):
        path.mkdir()
    (source / "SKILL.md").write_text("local")
    monkeypatch.setattr(skills, "SKILLS_DIR", root)
    mkdir = skills.os.mkdir

    def changed_root(path, mode=0o777, *, dir_fd=None):
        if dir_fd is not None and path == "demo":
            root.rename(tmp_path / "old")
            root.symlink_to(outside, target_is_directory=True)
        return mkdir(path, mode, dir_fd=dir_fd)

    monkeypatch.setattr(skills.os, "mkdir", changed_root)
    with pytest.raises(ValueError, match="root changed"):
        skills.install_local_skill(source, approved=True)
    assert list(outside.iterdir()) == []


@pytest.mark.skipif(__import__("os").name != "nt", reason="Windows directory junction")
def test_windows_junction_is_never_an_installed_skill(tmp_path, monkeypatch):
    import subprocess

    root = tmp_path / "skills"
    outside = tmp_path / "external"
    outside.mkdir()
    root.mkdir()
    manifest = outside / "SKILL.md"
    manifest.write_text("# Keep")
    subprocess.run(["cmd.exe", "/d", "/c", "mklink", "/J", str(root / "demo"), str(outside)], check=True)
    monkeypatch.setattr(skills, "SKILLS_DIR", root)
    assert skills.list_skills() == []
    with pytest.raises(PermissionError):
        skills.inspect_installed_skill("demo")
    with pytest.raises(FileNotFoundError):
        skills.remove_skill("demo", approved=True)
    assert manifest.read_text() == "# Keep"


@pytest.mark.skipif(__import__("os").name != "nt", reason="Windows sharing semantics")
def test_windows_skill_directory_cannot_be_renamed_while_in_use(tmp_path):
    target = tmp_path / "skills"
    target.mkdir()
    with skills._pin_windows_directory(target):
        with pytest.raises(PermissionError):
            target.rename(tmp_path / "displaced")
    target.rename(tmp_path / "displaced")


def test_pinned_install_uses_old_revision_and_checks_metadata(tmp_path, monkeypatch):
    import subprocess
    repo = tmp_path / "source"
    repo.mkdir()
    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()
    git("init")
    manifest = repo / "SKILL.md"
    manifest.write_text('+++\nname="demo"\npython_min="3.11"\n+++\nOld instructions.')
    git("add", ".")
    git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-m", "first")
    first = git("rev-parse", "HEAD")
    manifest.write_text("# New")
    git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-am", "second")
    url = "https://github.com/example/demo"
    run = skills.run_managed_process
    monkeypatch.setattr(skills, "run_managed_process", lambda cmd, **kw:
                        run([str(repo) if arg == url else arg for arg in cmd], **kw))
    monkeypatch.setattr(skills, "SKILLS_DIR", tmp_path / "installed")
    skills.install_github_skill(url, revision=first, approved=True)
    item = skills.inspect_installed_skill("demo")
    assert item["content"].endswith("Old instructions.") and item["metadata"]["name"] == "demo"
    with pytest.raises(ValueError, match="full Git commit"):
        skills.install_github_skill(url, revision="HEAD", approved=True)
    manifest.write_text('+++\nplatforms=["never-supported"]\n+++\nDo something.')
    with pytest.raises(ValueError, match="incompatible"):
        skills.install_local_skill(repo, approved=True)
