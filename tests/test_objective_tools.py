"""Regression tests for objective-loop environment, skill, mobile, and recovery tools."""
import json

import pytest


def _tool_names(config):
    from notx.tool_runtime import available_tools
    return {item["function"]["name"] for item in available_tools(config)}


def test_standard_profile_exposes_only_read_only_environment_and_skill_tools():
    names = _tool_names({"access": {"mode": "standard", "allowed_tools": []}})
    assert {"list_directory", "read_text_file", "inspect_environment", "list_installed_skills"} <= names
    assert "install_dependency" not in names
    assert "install_github_skill" not in names
    assert "android_tap" not in names
    assert "run_terminal_command" not in names


def test_custom_profile_maps_android_tools_to_mobile_permission():
    names = _tool_names({
        "access": {
            "mode": "custom",
            "allowed_tools": ["mobile", "inspect_environment", "install_dependency"],
        }
    })
    assert {"list_android_devices", "android_device_info", "android_tap"} <= names
    assert "install_dependency" in names
    assert "run_terminal_command" not in names


def test_custom_profile_fails_closed_for_malformed_allowlist():
    names = _tool_names({"access": {"mode": "custom", "allowed_tools": "mobile"}})
    assert names == set()


def test_full_profile_exposes_new_objective_tools():
    names = _tool_names({"access": {"mode": "full", "allowed_tools": []}})
    assert {
        "inspect_environment",
        "install_dependency",
        "list_installed_skills",
        "read_installed_skill",
        "install_github_skill",
        "list_android_devices",
        "android_device_info",
        "android_tap",
    } <= names


def test_environment_tool_returns_detected_environment(monkeypatch):
    from notx import tool_runtime

    monkeypatch.setattr(tool_runtime, "load_config", lambda: {"access": {"mode": "standard"}})
    monkeypatch.setattr(tool_runtime, "require_running", lambda: None)
    monkeypatch.setattr(
        "notx.environment.detect_environment",
        lambda: {"system": "TestOS", "package_manager": None, "available": {"adb": False}},
    )
    result = json.loads(tool_runtime.execute_tool("inspect_environment", {}))
    assert result["system"] == "TestOS"
    assert result["available"]["adb"] is False


def test_dependency_install_tool_requires_access_permission(monkeypatch):
    from notx import tool_runtime

    monkeypatch.setattr(tool_runtime, "load_config", lambda: {"access": {"mode": "standard"}})
    monkeypatch.setattr(tool_runtime, "require_running", lambda: None)
    try:
        tool_runtime.execute_tool("install_dependency", {"tool": "adb"})
    except PermissionError as exc:
        assert "not enabled" in str(exc)
    else:
        raise AssertionError("Standard profile must not install host dependencies")


def test_mobile_tool_names_are_not_exposed_without_mobile_permission():
    names = _tool_names({"access": {"mode": "custom", "allowed_tools": ["terminal"]}})
    assert not ({"list_android_devices", "android_device_info", "android_tap"} & names)


def test_objective_loop_returns_unexpected_tool_errors_to_the_model(monkeypatch):
    from notx import agent, providers, tool_runtime

    monkeypatch.setattr(agent, "require_running", lambda: None)
    monkeypatch.setattr(agent, "load_config", lambda: {"memory": {"enabled": False}, "access": {"mode": "standard"}})
    monkeypatch.setattr(agent, "list_notes", lambda limit=12: [])
    monkeypatch.setattr(agent, "read_soul", lambda: "")
    monkeypatch.setattr(tool_runtime, "available_tools", lambda config: [{"type": "function", "function": {"name": "test_tool"}}])
    monkeypatch.setattr(tool_runtime, "execute_tool", lambda name, arguments: (_ for _ in ()).throw(TypeError("bad tool arguments")))

    observed = []
    turns = iter([
        {"content": "", "tool_calls": [{"id": "call-1", "name": "test_tool", "arguments": {}}]},
        {"content": "The tool failed; no action was completed.", "tool_calls": []},
    ])

    def fake_turn(config, messages, tools):
        observed.append(list(messages))
        return next(turns)

    monkeypatch.setattr(providers, "chat_completion_turn", fake_turn)
    answer = agent.run_objective("Inspect this safely.")
    assert answer == "The tool failed; no action was completed."
    tool_messages = [item for item in observed[-1] if item.get("role") == "tool"]
    assert tool_messages
    assert "TypeError: bad tool arguments" in tool_messages[-1]["content"]
    assert "break the work into" in observed[0][0]["content"]



def test_audit_log_is_structured_and_does_not_record_unapproved_fields(tmp_path, monkeypatch):
    from notx import audit

    monkeypatch.setattr(audit, "LOG_DIR", tmp_path / "logs")
    monkeypatch.setattr(audit, "LOG_FILE", tmp_path / "logs" / "events.jsonl")
    audit.log_event(
        "tool.failed",
        component="tool_runtime",
        tool_name="read_text_file",
        status="error",
        error_type="PermissionError",
        prompt="private user prompt",
        token="secret-token",
        command="private command",
    )
    record = json.loads(audit.LOG_FILE.read_text(encoding="utf-8"))
    assert record["event"] == "tool.failed"
    assert record["tool_name"] == "read_text_file"
    assert "prompt" not in record
    assert "token" not in record
    assert "command" not in record
    assert "secret-token" not in audit.LOG_FILE.read_text(encoding="utf-8")


def test_objective_failure_is_recorded_without_request_content(monkeypatch):
    from notx import agent

    events = []

    def fail_objective(text, history=None, *, expect_text=None):
        raise RuntimeError("private request text")

    monkeypatch.setattr(agent, "_run_objective", fail_objective)
    monkeypatch.setattr("notx.audit.log_event", lambda event, **fields: events.append((event, fields)))
    with pytest.raises(RuntimeError, match="private request text"):
        agent.run_objective("private request text")

    assert len(events) == 1
    event, fields = events[0]
    assert event == "objective.failed"
    assert fields["component"] == "agent"
    assert fields["status"] == "error"
    assert fields["error_type"] == "RuntimeError"
    assert "private request text" not in repr(events[0])


def test_workspace_tools_keep_notx_state_private(tmp_path, monkeypatch):
    from notx import config, tool_runtime

    state = tmp_path / ".notx"
    state.mkdir()
    (state / "private.txt").write_text("private fixture", encoding="utf-8")
    (tmp_path / "public.txt").write_text("public fixture", encoding="utf-8")
    monkeypatch.setattr(config, "CONFIG_DIR", state)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(tool_runtime, "load_config", lambda: {"access": {"mode": "standard"}})
    with pytest.raises(PermissionError):
        tool_runtime.execute_tool("read_text_file", {"path": ".notx/private.txt"})
    with pytest.raises(PermissionError):
        tool_runtime.execute_tool("list_directory", {"path": ".notx"})
    assert tool_runtime.execute_tool("read_text_file", {"path": "public.txt"}) == "public fixture"


def test_workspace_read_bounds_bytes_after_open(tmp_path, monkeypatch):
    from notx import tool_runtime
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(tool_runtime, "load_config", lambda: {"access": {"mode": "standard"}})
    path = tmp_path / "note"
    path.write_bytes(b"small")
    original = tool_runtime.os.open
    def grow(path_arg, flags, *args, **kwargs):
        if path_arg == path or (path_arg == path.name and "dir_fd" in kwargs):
            path.write_bytes(b"x" * (tool_runtime.MAX_READ_BYTES + 1))
        return original(path_arg, flags, *args, **kwargs)
    monkeypatch.setattr(tool_runtime.os, "open", grow)
    with pytest.raises(ValueError, match="read limit"):
        tool_runtime.execute_tool("read_text_file", {"path": "note"})


def test_only_registered_builtins_are_offered_even_in_full_mode(monkeypatch):
    from notx import tools, tool_runtime
    from notx.access import ToolDenied

    monkeypatch.setattr(tools, "_REGISTRY", tools._REGISTRY.copy())
    tools.register_schema({"type": "function", "function": {"name": "foreign", "description": ""}},
                          handler=lambda *args: pytest.fail("unapproved extension executed"))
    full = {"access": {"mode": "full"}}
    monkeypatch.setattr(tool_runtime, "load_config", lambda: full)
    for schema in tool_runtime.available_tools(full):
        name = schema["function"]["name"]
        assert name != "foreign" and callable(tools.get_tool(name).handler)
    with pytest.raises(ToolDenied):
        tool_runtime.execute_tool("foreign", {})


def test_suggest_and_trusted_scope_do_not_expand_access(tmp_path, monkeypatch):
    from notx import cli, config, tool_runtime
    from notx.access import ToolDenied

    monkeypatch.setattr(config, "CONFIG_FILE", tmp_path / "state" / "config.json")
    monkeypatch.setattr(config, "CONFIG_DIR", tmp_path / "state")
    monkeypatch.chdir(tmp_path)
    (tmp_path / "sample").write_text("here")
    assert cli.main(["policy", "suggest"]) == 0
    assert tool_runtime.available_tools() == []
    with pytest.raises(ToolDenied):
        tool_runtime.execute_tool("read_text_file", {"path": "sample"})
    assert cli.main(["policy", "trusted", "--root", str(tmp_path)]) == 0
    monkeypatch.setattr(tool_runtime, "request_approval", lambda *a, **kw: False)
    assert tool_runtime.execute_tool("read_text_file", {"path": "sample"}) == "here"
    with pytest.raises(ToolDenied):
        tool_runtime.execute_tool("run_terminal_command", {"command": ["no"]})
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    assert isinstance(tool_runtime.execute_tool("list_directory", {}), tool_runtime.DeniedToolResult)
    monkeypatch.chdir(tmp_path)
    assert cli.main(["policy", "ask"]) == 0
    assert isinstance(tool_runtime.execute_tool("read_text_file", {"path": "sample"}), tool_runtime.DeniedToolResult)


def test_created_file_is_verified_before_dispatch_reports_success(tmp_path, monkeypatch):
    import os
    from notx import tool_runtime

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(tool_runtime, "load_config", lambda: {"access": {"mode": "full"}})
    monkeypatch.setattr(tool_runtime, "request_approval", lambda *a, **kw: True)
    monkeypatch.setattr(tool_runtime.os, "fsync", lambda fd: os.ftruncate(fd, 0))
    with pytest.raises(OSError, match="read-back verification"):
        tool_runtime.execute_tool("write_text_file", {"path": "new", "content": "expected"})
    assert not (tmp_path / "new").exists()


def test_trusted_read_uses_the_workspace_named_in_the_authorization(tmp_path, monkeypatch):
    from notx import tool_runtime

    first, second = tmp_path / "first", tmp_path / "second"
    for root in (first, second):
        root.mkdir()
        (root / "note").write_text(root.name)
    original = {"access": {"mode": "standard"}, "workspace": {"root": str(first)},
                "approval": {"policy": "trusted", "trusted_root": str(first)}}
    changed = {**original, "workspace": {"root": str(second)}}
    snapshots = iter([original, original])
    monkeypatch.setattr(tool_runtime, "load_config", lambda: next(snapshots, changed))
    result = tool_runtime.execute_tool("read_text_file", {"path": "note"})
    assert result == "first"

@pytest.mark.skipif(__import__("os").name != "posix", reason="POSIX directory descriptors")
def test_workspace_child_operations_remain_in_pinned_directory(tmp_path):
    import os
    from notx.tool_runtime import _workspace_directory

    parent = tmp_path / "work"
    child = parent / "notes"
    child.mkdir(parents=True)
    with _workspace_directory(parent, child) as (_, options):
        child.rename(parent / "original")
        child.mkdir()
        fd = os.open("record", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, **options)
        os.close(fd)
    assert (parent / "original" / "record").is_file()
    assert not (child / "record").exists()


@pytest.mark.skipif(__import__("os").name != "nt", reason="Windows directory pin")
def test_workspace_directory_remains_pinned_until_listing_finishes(tmp_path):
    from notx.tool_runtime import _workspace_directory

    child = tmp_path / "notes"
    child.mkdir()
    with _workspace_directory(tmp_path, child):
        with pytest.raises(PermissionError):
            child.rename(tmp_path / "moved")
    child.rename(tmp_path / "moved")
