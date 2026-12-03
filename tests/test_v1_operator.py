"""V1 operator boundaries, using only synthetic private data."""
import json

import pytest

from notx import cli, config, doctor, environment, providers, skills, tool_runtime


def test_state_is_private_even_inside_workspace(tmp_path, monkeypatch):
    state = tmp_path / "state"
    state.mkdir()
    (state / "config.json").write_text('{"marker": "private"}')
    monkeypatch.setattr(config, "CONFIG_DIR", state)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(tool_runtime, "load_config", lambda: {"access": {"mode": "standard"}})
    with pytest.raises(PermissionError):
        tool_runtime.execute_tool("read_text_file", {"path": "state/config.json"})
    (tmp_path / "public.txt").write_text("visible")
    assert tool_runtime.execute_tool("read_text_file", {"path": "public.txt"}) == "visible"


def test_redirected_skill_root_is_not_an_installation(tmp_path, monkeypatch):
    outside = tmp_path / "external" / "demo"
    outside.mkdir(parents=True)
    (outside / "SKILL.md").write_text("not installed")
    root = tmp_path / "skills"
    try:
        root.symlink_to(outside.parent, target_is_directory=True)
    except OSError:
        pytest.skip("Directory symlinks unavailable")
    monkeypatch.setattr(skills, "SKILLS_DIR", root)
    monkeypatch.setattr(tool_runtime, "load_config", lambda: {"access": {"mode":"custom","allowed_tools":["read_installed_skill"]}})
    assert skills.list_skills() == []
    with pytest.raises(PermissionError):
        tool_runtime.execute_tool("read_installed_skill", {"name":"demo"})


@pytest.mark.parametrize("field,value", [("api_key", None), ("model", {"private":"data"}), ("base_url", "https://user:private@example.invalid")])
def test_invalid_saved_provider_is_private_and_never_contacted(tmp_path, monkeypatch, capsys, field, value):
    path = tmp_path / "config.json"
    provider = dict(name="openai", model="example", api_key="dummy", base_url="")
    provider[field] = value
    path.write_text(json.dumps({"provider":provider}))
    monkeypatch.setattr(config, "CONFIG_FILE", path)
    monkeypatch.setattr(doctor, "CONFIG_DIR", tmp_path)
    monkeypatch.setattr(providers, "_post_json", lambda *a: pytest.fail("contacted invalid provider"))
    for args in (["doctor"], ["model"], ["status"], ["model", "--verify"]):
        assert cli.main(args) != 0
        output = capsys.readouterr()
        assert "private" not in (output.out + output.err).replace(str(tmp_path), "")
    for invoke in (providers.chat_completion, lambda c,m: providers.chat_completion_turn(c,m,[{}])):
        with pytest.raises((RuntimeError, ValueError)):
            invoke({"provider":provider}, [{"role":"user","content":"hello"}])


def test_setup_eof_leaves_previous_settings_untouched(tmp_path, monkeypatch):
    path = tmp_path / "config.json"
    path.write_text('{"memory":{"enabled":false}}')
    monkeypatch.setattr(config, "CONFIG_FILE", path)
    def closed(_prompt):
        raise EOFError
    monkeypatch.setattr("builtins.input", closed)
    assert cli.main(["setup"]) == 1
    assert json.loads(path.read_text()) == {"memory":{"enabled":False}}


def test_termux_without_pkg_does_not_select_linux_manager(monkeypatch):
    monkeypatch.setenv("PREFIX", "/data/data/com.termux/files/usr")
    monkeypatch.setattr(environment.shutil, "which", lambda name: "/bin/apt-get" if name == "apt-get" else None)
    monkeypatch.setattr(environment.platform, "machine", lambda: "aarch64")
    info = environment.detect_environment()
    assert info["termux"] and info["machine"] == "aarch64"
    assert info["package_manager"] is None
    with pytest.raises(RuntimeError, match="pkg"):
        environment.install_dependency("git")


def test_broken_executable_is_not_reported_as_installed(tmp_path, monkeypatch):
    import sys
    monkeypatch.setattr(environment, "detect_environment", lambda: {
        "package_manager": "termux", "executables": {"git": sys.executable},
        "available": {"git": True}})
    monkeypatch.setattr(environment, "VERSION_ARGS", {"git": ["-c", "raise SystemExit(1)"]})
    with pytest.raises(RuntimeError, match="version check"):
        environment.install_dependency("git")


@pytest.mark.parametrize("text", [None, {"not": "text"}])
def test_anthropic_invalid_text_is_not_a_verified_response(monkeypatch, text):
    monkeypatch.setattr(providers, "_post_json", lambda *a: {"content":[{"type":"text","text":text}]})
    cfg = {"provider":{"name":"anthropic","model":"fixture","api_key":"dummy"}}
    with pytest.raises(RuntimeError, match="text"):
        providers.verify_provider(cfg)
    with pytest.raises(RuntimeError, match="text"):
        providers.chat_completion_turn(cfg,[{"role":"user","content":"hello"}],[{}])


def test_setup_rejects_malformed_access_without_modifying_state(tmp_path, monkeypatch, capsys):
    path = tmp_path / "config.json"
    path.write_text('{"access":null,"memory":{"enabled":false}}')
    monkeypatch.setattr(config, "CONFIG_FILE", path)
    choices = iter(["standard", "n"])
    monkeypatch.setattr("builtins.input", lambda _: next(choices))
    assert cli.main(["setup", "--line"]) == 2
    assert "Access configuration" in capsys.readouterr().err
    assert json.loads(path.read_text()) == {"access": None, "memory": {"enabled": False}}


@pytest.mark.parametrize("arguments", [["tap", "1", "2"], ["text", "hello"], ["key", "HOME"]])
def test_mobile_cli_denial_exits_unsuccessfully(arguments, monkeypatch, capsys):
    from notx import mobile

    monkeypatch.setattr(mobile, "load_config", lambda: {"access": {"mode": "full"}})
    monkeypatch.setattr(mobile, "_device", lambda serial: serial)
    monkeypatch.setattr(mobile, "request_approval", lambda *a, **kw: False)
    monkeypatch.setattr(mobile, "_run", lambda *a: pytest.fail("denied action executed"))
    assert cli.main(["mobile", arguments[0], "device-1", *arguments[1:]]) == 1
    assert "Cancelled." in capsys.readouterr().out


def _operator_cli(state, args, stdin=""):
    import os
    import subprocess
    import sys
    from pathlib import Path

    return subprocess.run(
        [sys.executable, "-m", "notx", *args], input=stdin, text=True,
        capture_output=True, timeout=10,
        env={**os.environ, "NOTX_HOME": str(state),
             "PYTHONPATH": str(Path(__file__).resolve().parents[1] / "src")},
    )


@pytest.mark.parametrize("answers", ["", "y\n"])
def test_resume_eof_keeps_original_stop_generation(tmp_path, answers):
    marker = tmp_path / "STOP"
    marker.write_text("test-generation\n")
    result = _operator_cli(tmp_path, ["resume"], answers)
    assert result.returncode == 1
    assert "Still stopped." in result.stdout
    assert "Traceback" not in result.stderr
    assert marker.read_text() == "test-generation\n"


@pytest.mark.parametrize(("command", "answers"), [
    (["memory", "delete", "1"], ""), (["memory", "clear"], ""),
    (["approval", "always-approval"], ""), (["soul", "edit"], "new identity\n.\n"),
])
def test_eof_cancels_pending_edit_without_changing_operator_data(tmp_path, command, answers):
    assert _operator_cli(tmp_path, ["memory", "add", "keep"]).returncode == 0
    assert _operator_cli(tmp_path, ["approval", "always-ask"]).returncode == 0
    (tmp_path / "SOUL.md").write_text("original")
    def snapshot():
        return {p.name: p.read_bytes() for p in tmp_path.iterdir() if p.is_file()}
    before = snapshot()
    result = _operator_cli(tmp_path, command, answers)
    assert result.returncode == 1
    assert "Traceback" not in result.stderr
    assert snapshot() == before
