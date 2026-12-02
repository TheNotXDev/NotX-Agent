from pathlib import Path

import pytest

from notx.approvals import approval_mode, request_approval, requires_approval, set_approval_mode
from notx.skills import install_local_skill, list_skills, remove_skill
from notx.soul import MAX_SOUL_CHARS, read_soul, soul_path, write_local_soul


def test_soul_default_is_available(tmp_path, monkeypatch):
    monkeypatch.setattr("notx.soul.CONFIG_DIR", tmp_path / "empty-home")
    assert "NotX" in read_soul()
    assert soul_path().name == "SOUL.md"


def test_local_soul_overrides_default(tmp_path, monkeypatch):
    monkeypatch.setattr("notx.soul.CONFIG_DIR", tmp_path)
    path = write_local_soul("# Custom identity")
    assert path == tmp_path / "SOUL.md"
    assert read_soul() == "# Custom identity"


def test_soul_size_is_bounded():
    with pytest.raises(ValueError, match="limit"):
        write_local_soul("x" * (MAX_SOUL_CHARS + 1))


def test_approval_defaults_to_ask():
    assert approval_mode({}) == "always_ask"
    assert requires_approval({}, "low")
    assert requires_approval({"approval": {"mode": "always_approval"}}, "high")


def test_always_approval_only_skips_routine_confirmation():
    config = {"approval": {"mode": "always_approval"}}
    assert not requires_approval(config, "low")
    assert not requires_approval(config, "medium")
    assert requires_approval(config, "high")
    assert requires_approval(config, "critical")


def test_high_risk_requires_exact_approve():
    config = {"approval": {"mode": "always_approval"}}
    assert request_approval("delete database", "high", config=config, ask=lambda _: "Approve")
    assert not request_approval("delete database", "high", config=config, ask=lambda _: "yes")


def test_always_approval_setting_persists(tmp_path, monkeypatch):
    monkeypatch.setattr("notx.config.CONFIG_DIR", tmp_path)
    monkeypatch.setattr("notx.config.CONFIG_FILE", tmp_path / "config.json")
    set_approval_mode("always_approval")
    assert approval_mode(__import__("notx.config", fromlist=["load_config"]).load_config()) == "always_approval"


def test_skill_installation_requires_approval_and_copies_manifest(tmp_path, monkeypatch):
    source = tmp_path / "my-skill"
    source.mkdir()
    (source / "SKILL.md").write_text("# Example skill\nInstructions only.", encoding="utf-8")
    monkeypatch.setattr("notx.skills.SKILLS_DIR", tmp_path / "installed")
    with pytest.raises(PermissionError):
        install_local_skill(source)
    target = install_local_skill(source, approved=True)
    assert (target / "SKILL.md").is_file()
    assert len(list_skills()) == 1


def test_skill_remove_requires_approval(tmp_path, monkeypatch):
    source = tmp_path / "demo"
    source.mkdir()
    (source / "SKILL.md").write_text("# Demo", encoding="utf-8")
    monkeypatch.setattr("notx.skills.SKILLS_DIR", tmp_path / "installed")
    target = install_local_skill(source, approved=True)
    with pytest.raises(PermissionError):
        remove_skill("demo")
    remove_skill("demo", approved=True)
    assert not target.exists()



def test_approval_timeout_retries_then_cancels(monkeypatch):
    from notx import approvals
    waits = []
    monkeypatch.setattr(approvals, "_readline_timeout", lambda seconds: waits.append(seconds) or None)
    notices = []
    allowed = approvals.request_approval(
        "install package", "medium", config={},
        timeout_seconds=300, retries=3, notify=notices.append,
    )
    assert not allowed
    assert waits == [300, 300, 300, 300]
    assert any("Approval reminder 3/3" in item for item in notices)
    assert any("cancelled" in item.lower() for item in notices)


def test_approval_explicit_cancel_stops_without_retries():
    from notx.approvals import request_approval
    prompts = []
    allowed = request_approval(
        "change system settings", "high", config={},
        ask=lambda prompt: prompts.append(prompt) or "Cancel",
    )
    assert not allowed
    assert len(prompts) == 1


def test_approval_rejects_invalid_retry_count():
    from notx.approvals import request_approval
    with pytest.raises(ValueError, match="retries"):
        request_approval("action", "low", config={}, retries=99)


def test_always_approval_skips_routine_prompt():
    from notx.approvals import request_approval
    def unexpected_prompt(_):
        raise AssertionError("Routine prompt should be skipped in Always Approval mode")
    assert request_approval(
        "install a known package", "medium",
        config={"approval": {"mode": "always_approval"}},
        ask=unexpected_prompt,
    )


def test_terminal_runner_preserves_empty_argument(monkeypatch):
    import sys
    from notx import terminal
    monkeypatch.setattr(terminal, "load_config", lambda: {"access": {"mode": "full"}})
    monkeypatch.setattr(terminal, "is_stopped", lambda: False)
    assert terminal.run_command(
        [sys.executable, "-c", "import sys; assert sys.argv[1] == ''", ""],
        confirmed=True,
    ) == 0


def test_github_skill_install_clones_without_executing_repo_code(tmp_path, monkeypatch):
    from notx import skills
    monkeypatch.setattr(skills, "SKILLS_DIR", tmp_path / "installed")

    def fake_managed_run(command, **kwargs):
        checkout = Path(command[-1])
        checkout.mkdir()
        (checkout / "SKILL.md").write_text("# Remote demo", encoding="utf-8")
        return {"exit_code": 0, "stopped": False, "timed_out": False}

    monkeypatch.setattr(skills, "run_managed_process", fake_managed_run)
    installed = skills.install_github_skill(
        "https://github.com/example/demo", approved=True
    )
    assert installed.name == "demo"
    assert (installed / "SKILL.md").read_text(encoding="utf-8") == "# Remote demo"


def test_github_skill_install_rejects_non_github_url():
    from notx.skills import install_github_skill
    with pytest.raises(ValueError, match="GitHub"):
        install_github_skill("https://example.com/owner/repo", approved=True)

import pytest


def test_detect_environment_reports_package_manager(monkeypatch):
    from notx import environment
    monkeypatch.setattr(environment.platform, "system", lambda: "Linux")
    monkeypatch.setattr(environment.platform, "release", lambda: "test")
    monkeypatch.setattr(environment.platform, "machine", lambda: "x86_64")
    monkeypatch.setattr(environment.shutil, "which", lambda name: "/usr/bin/" + name if name == "apt-get" else None)
    info = environment.detect_environment()
    assert info["package_manager"] == "apt"
    assert info["system"] == "Linux"


def test_install_dependency_rejects_unknown_tool():
    from notx.environment import install_dependency
    with pytest.raises(ValueError, match="Unsupported"):
        install_dependency("random-command")


def test_install_dependency_skips_existing_tool(monkeypatch):
    from notx import environment

    monkeypatch.setattr(environment, "detect_environment", lambda: {
        "package_manager": "apt", "available": {"git": True}, "executables": {"git": "/fixture/git"}
    })

    def probe(command, **kwargs):
        assert command == ["/fixture/git", "--version"]
        return {"exit_code": 0, "stopped": False, "timed_out": False, "output": "git version 2.0"}

    def unexpected(*args, **kwargs):
        pytest.fail("Existing dependency should not prompt for or run an installation.")

    monkeypatch.setattr(environment.subprocess, "run", probe)
    monkeypatch.setattr(environment, "request_approval", unexpected)
    monkeypatch.setattr(environment, "run_managed_process", unexpected)
    result = environment.install_dependency("git")
    assert result["already_available"] and result["verified"]
    assert not result["installed"]
    assert result["version"] == "git version 2.0"


@pytest.mark.skipif(not hasattr(__import__("os"), "geteuid"), reason="Unix effective-UID check only")
def test_install_dependency_requires_admin_without_invoking_sudo(monkeypatch):
    from notx import environment
    monkeypatch.setattr(environment, "detect_environment", lambda: {
        "package_manager": "apt", "available": {"git": False}
    })
    monkeypatch.setattr(environment.os, "geteuid", lambda: 1000)
    with pytest.raises(RuntimeError, match="will not invoke sudo"):
        environment.install_dependency("git")


def test_approval_natural_language_refusal_cancels():
    from notx.approvals import request_approval
    assert not request_approval(
        "install dependency", "medium", config={},
        ask=lambda _: "Don't do this",
    )


@pytest.mark.parametrize("approved,has_executable", [(True, True), (True, False), (False, False)])
def test_dependency_install_runs_only_after_approval(monkeypatch, approved, has_executable):
    from notx import environment

    events = []
    def detect():
        path = "/fixture/git" if "install" in events and has_executable else None
        return {
            "package_manager": "termux",
            "available": {"git": path is not None},
            "executables": {"git": path},
        }

    def approve(*args, **kwargs):
        events.append("approval")
        return approved

    def install(command, **kwargs):
        assert command == ["pkg", "install", "-y", "git"]
        events.append("install")
        return {"exit_code": 0, "stopped": False, "timed_out": False}

    def probe(command, **kwargs):
        assert command == ["/fixture/git", "--version"]
        events.append("probe")
        return {"exit_code": 0, "stopped": False, "timed_out": False, "output": "git version 2.0"}

    monkeypatch.setattr(environment, "detect_environment", detect)
    monkeypatch.setattr(environment, "load_config", lambda: {})
    monkeypatch.setattr(environment, "request_approval", approve)
    monkeypatch.setattr(environment, "run_managed_process",
                        lambda command, **kwargs: (install if command[0] == "pkg" else probe)(command, **kwargs))

    if not approved:
        result = environment.install_dependency("git")
        assert result["cancelled"] and not result["installed"]
        assert events == ["approval"]
    elif not has_executable:
        with pytest.raises(RuntimeError, match="failed post-install verification"):
            environment.install_dependency("git")
        assert events == ["approval", "install"]
    else:
        result = environment.install_dependency("git")
        assert result["installed"] and result["verified"]
        assert events == ["approval", "install", "probe"]


def test_verify_dependency_probe_is_emergency_stop_aware(monkeypatch):
    from notx import environment
    monkeypatch.setattr(environment, "detect_environment", lambda: {
        "executables": {"git": "/usr/bin/git"}
    })
    calls = []
    monkeypatch.setattr(environment, "run_managed_process", lambda command, **kwargs:
        calls.append((command, kwargs)) or {
            "exit_code": 130, "stopped": True, "timed_out": False, "output": ""
        })
    result = environment.verify_dependency("git")
    assert not result["verified"]
    assert "Emergency STOP" in result["detail"]
    assert calls[0][0] == ["/usr/bin/git", "--version"]
    assert calls[0][1]["timeout"] == 10
    assert calls[0][1]["capture_output"] is True


def test_available_tools_standard_is_read_only():
    from notx.tool_runtime import available_tools
    names = {item["function"]["name"] for item in available_tools({"access": {"mode": "standard"}})}
    assert names == {"list_directory", "read_text_file", "inspect_environment", "list_installed_skills"}


def test_available_tools_custom_respects_allowlist():
    from notx.tool_runtime import available_tools
    names = {item["function"]["name"] for item in available_tools({
        "access": {"mode": "custom", "allowed_tools": ["write_text_file"]}
    })}
    assert names == {"write_text_file"}


def test_workspace_tools_read_and_write_with_approval(tmp_path, monkeypatch):
    from notx import tool_runtime
    monkeypatch.chdir(tmp_path)
    config = {"access": {"mode": "full"}, "approval": {"mode": "always_approval"}}
    monkeypatch.setattr(tool_runtime, "load_config", lambda: config)
    monkeypatch.setattr(tool_runtime, "require_running", lambda: None)
    created = tool_runtime.execute_tool("write_text_file", {"path": "note.txt", "content": "hello"})
    assert "note.txt" in created
    assert tool_runtime.execute_tool("read_text_file", {"path": "note.txt"}) == "hello"


def test_workspace_tools_reject_path_escape(tmp_path, monkeypatch):
    from notx import tool_runtime
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(tool_runtime, "load_config", lambda: {"access": {"mode": "full"}})
    monkeypatch.setattr(tool_runtime, "require_running", lambda: None)
    with pytest.raises(PermissionError, match="outside"):
        tool_runtime.execute_tool("read_text_file", {"path": "../outside.txt"})


def test_workspace_tools_refuse_overwrite(tmp_path, monkeypatch):
    from notx import tool_runtime
    monkeypatch.chdir(tmp_path)
    (tmp_path / "existing.txt").write_text("keep", encoding="utf-8")
    monkeypatch.setattr(tool_runtime, "load_config", lambda: {"access": {"mode": "full"}})
    monkeypatch.setattr(tool_runtime, "require_running", lambda: None)
    with pytest.raises(FileExistsError, match="overwrite"):
        tool_runtime.execute_tool("write_text_file", {"path": "existing.txt", "content": "replace"})


def test_provider_tool_call_response_is_normalized(monkeypatch):
    from notx import providers
    monkeypatch.setattr(providers, "_post_json", lambda *args, **kwargs: {
        "choices": [{
            "message": {
                "content": None,
                "tool_calls": [{
                    "id": "call-1",
                    "function": {"name": "read_text_file", "arguments": '{"path":"README.md"}'},
                }],
            }
        }]
    })
    result = providers.chat_completion_turn(
        {"provider": {"name": "openai", "model": "test", "api_key": "key"}},
        [{"role": "user", "content": "read README"}],
        [{"type": "function", "function": {"name": "read_text_file", "parameters": {"type": "object"}}}],
    )
    assert result["content"] == ""
    assert result["tool_calls"] == [{
        "id": "call-1", "name": "read_text_file", "arguments": {"path": "README.md"}
    }]


def test_objective_loop_executes_enabled_tool_and_returns_final_text(monkeypatch):
    from notx import agent, providers, tool_runtime
    config = {"access": {"mode": "standard"}, "memory": {"enabled": False}}
    monkeypatch.setattr(agent, "load_config", lambda: config)
    monkeypatch.setattr(agent, "list_notes", lambda limit: [])
    monkeypatch.setattr(agent, "read_soul", lambda: "")
    monkeypatch.setattr(agent, "require_running", lambda: None)
    schema = [{"type": "function", "function": {"name": "list_directory", "parameters": {"type": "object"}}}]
    monkeypatch.setattr(tool_runtime, "available_tools", lambda cfg: schema)
    executed = []
    monkeypatch.setattr(tool_runtime, "execute_tool", lambda name, args: executed.append((name, args)) or '{"entries":[]}')
    calls = [
        {"content": "", "tool_calls": [{"id": "c1", "name": "list_directory", "arguments": {"path": "."}}]},
        {"content": "Workspace is empty.", "tool_calls": []},
    ]
    seen_messages = []
    def fake_turn(cfg, messages, tools):
        seen_messages.append(list(messages))
        return calls.pop(0)
    monkeypatch.setattr(providers, "chat_completion_turn", fake_turn)
    assert agent.run_objective("Inspect my workspace") == "Workspace is empty."
    assert executed == [("list_directory", {"path": "."})]
    assert seen_messages[1][-1]["role"] == "tool"


def test_terminal_command_capture_is_bounded_and_supervised(monkeypatch):
    import sys
    from notx import terminal
    monkeypatch.setattr(terminal, "load_config", lambda: {"access": {"mode": "full"}})
    monkeypatch.setattr(terminal, "is_stopped", lambda: False)
    monkeypatch.setattr(terminal, "require_running", lambda: None)
    result = terminal.run_command_capture(
        [sys.executable, "-c", "print('hello')"],
        confirmed=True,
        max_output_bytes=100,
    )
    assert result["exit_code"] == 0
    assert result["output"].strip() == "hello"
    assert not result["truncated"]


def test_model_terminal_tool_requires_high_risk_approval(monkeypatch):
    from notx import tool_runtime
    config = {"access": {"mode": "full"}, "approval": {"mode": "always_approval"}}
    monkeypatch.setattr(tool_runtime, "load_config", lambda: config)
    monkeypatch.setattr(tool_runtime, "require_running", lambda: None)
    prompts = []
    monkeypatch.setattr(tool_runtime, "request_approval", lambda action, risk, config: prompts.append((action, risk)) or False)
    monkeypatch.setattr("notx.terminal.run_command_capture", lambda *a, **k: (_ for _ in ()).throw(AssertionError("must not execute")))
    result = tool_runtime.execute_tool("run_terminal_command", {"command": ["echo", "unsafe"]})
    assert '"cancelled": true' in result
    assert prompts[0][1] == "high"


def test_custom_terminal_permission_exposes_terminal_agent_tool():
    from notx.tool_runtime import available_tools
    tools = available_tools({"access": {"mode": "custom", "allowed_tools": ["terminal"]}})
    assert "run_terminal_command" in {item["function"]["name"] for item in tools}


def test_telegram_settings_requires_user_allowlist(monkeypatch):
    from notx import telegram_bot
    monkeypatch.setattr(telegram_bot, "load_config", lambda: {
        "telegram": {"token": "token", "allowed_user_ids": [], "allowed_chat_ids": []}
    })
    monkeypatch.delenv("NOTX_TELEGRAM_TOKEN", raising=False)
    with pytest.raises(RuntimeError, match="allowed Telegram user"):
        telegram_bot._telegram_settings()


def test_telegram_settings_supports_negative_group_chat_ids(monkeypatch):
    from notx import telegram_bot
    monkeypatch.setattr(telegram_bot, "load_config", lambda: {
        "telegram": {
            "token": "token",
            "allowed_user_ids": [12345],
            "allowed_chat_ids": [-1001234567890],
        }
    })
    monkeypatch.delenv("NOTX_TELEGRAM_TOKEN", raising=False)
    token, users, chats = telegram_bot._telegram_settings()
    assert token == "token"
    assert users == {12345}
    assert chats == {-1001234567890}


def test_mobile_control_requires_explicit_access(monkeypatch):
    from notx import mobile
    monkeypatch.setattr(mobile, "load_config", lambda: {"access": {"mode": "standard"}})
    with pytest.raises(PermissionError, match="Mobile control is disabled"):
        mobile.list_devices()


def test_mobile_text_rejects_shell_metacharacters(monkeypatch):
    from notx import mobile
    config = {"access": {"mode": "full"}}
    monkeypatch.setattr(mobile, "load_config", lambda: config)
    monkeypatch.setattr(mobile, "require_running", lambda: None)
    monkeypatch.setattr(mobile, "_device", lambda serial: serial)
    with pytest.raises(ValueError, match="shell metacharacters"):
        mobile.type_text("device-1", "hello; reboot")


def test_mobile_key_allowlist_rejects_arbitrary_keyevent(monkeypatch):
    from notx import mobile
    monkeypatch.setattr(mobile, "load_config", lambda: {"access": {"mode": "full"}})
    monkeypatch.setattr(mobile, "require_running", lambda: None)
    monkeypatch.setattr(mobile, "_device", lambda serial: serial)
    with pytest.raises(ValueError, match="Unsupported key"):
        mobile.press_key("device-1", "SHELL")


def test_github_skill_install_rejects_symlink_escape(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from notx import skills
    monkeypatch.setattr(skills, "SKILLS_DIR", tmp_path / "installed")
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "SKILL.md").write_text("# outside", encoding="utf-8")

    def fake_managed_run(command, **kwargs):
        checkout = Path(command[-1])
        checkout.mkdir()
        try:
            (checkout / "escape").symlink_to(outside, target_is_directory=True)
        except OSError:
            pytest.skip("Symlink creation is unavailable on this Windows runner.")
        return {"exit_code": 0, "stopped": False, "timed_out": False}

    monkeypatch.setattr(skills, "run_managed_process", fake_managed_run)
    with pytest.raises(ValueError, match="symbolic links"):
        skills.install_github_skill(
            "https://github.com/example/demo",
            subdirectory="escape",
            approved=True,
        )



def test_approval_prompt_escapes_terminal_control_sequences():
    prompts = []
    approved = request_approval(
        "Run command \x1b[2J\nFake approval",
        "high",
        config={},
        ask=lambda prompt: prompts.append(prompt) or "Cancel",
        notify=lambda message: None,
    )
    assert not approved
    assert len(prompts) == 1
    assert "\\x1b[2J" in prompts[0]
    assert "\\x0aFake approval" in prompts[0]
    assert "\x1b" not in prompts[0]
