"""Regression tests for objective-loop environment, skill, and mobile tools."""
import json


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
