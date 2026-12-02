"""Permission-enforced built-in tools for the NotX objective loop."""
from __future__ import annotations

import json
import os
import stat
from heapq import nsmallest
from pathlib import Path
from typing import Any

from .access import ToolDenied
from .approvals import request_approval
from . import config as local_state
from .config import load_config
from .safety import supervised, EmergencyStop, require_running


class DeniedToolResult(str):
    """A caller can display the result, but an objective must stop here."""


def mobile_result(value: str) -> str:
    return json.dumps({"result": value}, ensure_ascii=False)

MAX_READ_BYTES = 200_000
MAX_WRITE_CHARS = 100_000
MAX_DIRECTORY_ENTRIES = 100

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "list_directory",
            "description": "List names and types of entries in a directory inside the NotX workspace.",
            "parameters": {"type": "object", "properties": {"path": {"type": "string", "description": "Workspace-relative directory path; defaults to ."}}, "required": [], "additionalProperties": False},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_text_file",
            "description": "Read a UTF-8 text file inside the NotX workspace. Maximum 200 KB.",
            "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"], "additionalProperties": False},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_text_file",
            "description": "Create a new UTF-8 text file inside the NotX workspace. Existing files are never overwritten.",
            "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "content": {"type": "string"}}, "required": ["path", "content"], "additionalProperties": False},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_terminal_command",
            "description": "Run an argv command in the NotX workspace. Never use shell syntax. Requires terminal permission and explicit high-risk approval.",
            "parameters": {"type": "object", "properties": {"command": {"type": "array", "items": {"type": "string"}, "minItems": 1}}, "required": ["command"], "additionalProperties": False},
        },
    },

    {
        "type": "function",
        "function": {
            "name": "inspect_environment",
            "description": "Inspect the current operating system, package manager, and availability of supported tools. Does not install or change anything.",
            "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "install_dependency",
            "description": "Install one supported dependency (git, python, adb, curl, ffmpeg) using the detected package manager after operator approval.",
            "parameters": {"type": "object", "properties": {"tool": {"type": "string", "enum": ["git", "python", "adb", "curl", "ffmpeg"]}}, "required": ["tool"], "additionalProperties": False},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_installed_skills",
            "description": "List installed local SKILL.md instruction packs. Skills are instructions and are never executed as code.",
            "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_installed_skill",
            "description": "Read the SKILL.md content of one installed skill by its name.",
            "parameters": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"], "additionalProperties": False},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "install_github_skill",
            "description": "Download one SKILL.md instruction pack from a public GitHub repository after operator approval. Repository code is not executed.",
            "parameters": {"type": "object", "properties": {"repository_url": {"type": "string"}, "subdirectory": {"type": "string"}}, "required": ["repository_url"], "additionalProperties": False},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_android_devices",
            "description": "List Android devices already authorized through ADB. Requires the mobile permission.",
            "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "android_device_info",
            "description": "Read basic model and Android version details from an authorized ADB device.",
            "parameters": {"type": "object", "properties": {"serial": {"type": "string"}}, "required": ["serial"], "additionalProperties": False},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "android_tap",
            "description": "Tap coordinates on an authorized Android device. This is a high-risk action and always requires explicit approval.",
            "parameters": {"type": "object", "properties": {"serial": {"type": "string"}, "x": {"type": "integer", "minimum": 0}, "y": {"type": "integer", "minimum": 0}}, "required": ["serial", "x", "y"], "additionalProperties": False},
        },
    },
]

# Register provider-facing schemas once. All access profiles filter this registry.
# Execution remains explicitly dispatched in execute_tool(); this is not a
# handler-driven registry. Approval checks remain in the individual handlers.
from .tools import get_tool, list_schemas, register_schema

for _schema in TOOL_SCHEMAS:
    _name = _schema["function"]["name"]
    register_schema(
        _schema,
        requires_confirmation=_name in {
            "run_terminal_command", "write_text_file", "install_dependency",
            "install_github_skill", "android_tap",
        },
    )


def workspace_root(config: dict | None = None) -> Path:
    config = config or load_config()
    section = config.get("workspace", {})
    configured = section.get("root", "") if isinstance(section, dict) else ""
    root = Path(configured).expanduser() if configured else Path.cwd()
    return root.resolve()


def _workspace_path(value: str, *, must_exist: bool) -> Path:
    if not isinstance(value, str) or not value or "\x00" in value:
        raise ValueError("A valid workspace-relative path is required.")
    root = workspace_root()
    candidate = Path(value).expanduser()
    if candidate.is_absolute() and candidate.is_symlink():
        raise PermissionError("Symbolic-link paths are not accepted by workspace tools.")
    if not candidate.is_absolute() and (root / candidate).is_symlink():
        raise PermissionError("Symbolic-link paths are not accepted by workspace tools.")
    if candidate.is_absolute():
        candidate = candidate.resolve()
    else:
        candidate = (root / candidate).resolve()
    try:
        candidate.relative_to(root)
    except ValueError:
        raise PermissionError("Path is outside the configured NotX workspace.") from None
    if candidate.is_relative_to(local_state.CONFIG_DIR.resolve()):
        raise ToolDenied("NotX private state is outside the workspace tool permissions.")
    if must_exist and not candidate.exists():
        raise FileNotFoundError(f"Workspace path not found: {value}")
    if not must_exist and candidate.exists():
        raise FileExistsError(f"Refusing to overwrite existing file: {value}")
    if not candidate.parent.exists() and not must_exist:
        raise FileNotFoundError("Parent directory does not exist; NotX will not create directories implicitly.")
    return candidate


def available_tools(config: dict | None = None) -> list[dict]:
    config = config or load_config()
    mode = config.get("access", {}).get("mode", "standard")
    allowed = config.get("access", {}).get("allowed_tools", [])
    if mode == "full":
        return list_schemas()
    if mode == "custom":
        names = set(allowed) if isinstance(allowed, list) and all(isinstance(item, str) for item in allowed) else set()
        return [
            schema for schema in list_schemas()
            if (("terminal" if schema["function"]["name"] == "run_terminal_command" else "mobile" if schema["function"]["name"] in ("list_android_devices", "android_device_info", "android_tap") else schema["function"]["name"]) in names)
        ]
    # Standard is intentionally read-only; inspection never changes the host.
    read_only = {"list_directory", "read_text_file", "inspect_environment", "list_installed_skills"}
    return [schema for schema in list_schemas() if schema["function"]["name"] in read_only]


def _require_current_grant(name: str) -> None:
    if name not in {item["function"]["name"] for item in available_tools(load_config())}:
        raise ToolDenied("Tool permission was revoked.")


@supervised
def execute_tool(name: str, arguments: dict[str, Any]) -> str:
    require_running()
    if not isinstance(arguments, dict):
        raise ValueError("Tool arguments must be a JSON object.")
    config = load_config()
    if get_tool(name) is None or name not in {item["function"]["name"] for item in available_tools(config)}:
        raise ToolDenied(f"Tool is not enabled by the current access profile: {name}")
    if name == "list_directory":
        if set(arguments) - {"path"}:
            raise ValueError("Unexpected list_directory argument.")
        path = _workspace_path(arguments.get("path", "."), must_exist=True)
        if not path.is_dir():
            raise ValueError("Requested path is not a directory.")
        entries = []
        for entry in nsmallest(MAX_DIRECTORY_ENTRIES, path.iterdir(), key=lambda item: item.name.casefold()):
            entries.append({"name": entry.name, "type": "symlink" if entry.is_symlink() else "directory" if entry.is_dir() else "file"})
        return json.dumps({"path": str(path.relative_to(workspace_root())), "entries": entries})
    if name == "read_text_file":
        if set(arguments) != {"path"}:
            raise ValueError("read_text_file requires only the path argument.")
        path = _workspace_path(arguments["path"], must_exist=True)
        expected = path.lstat()
        if not stat.S_ISREG(expected.st_mode):
            raise ValueError("Only regular workspace files can be read.")
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
        with os.fdopen(os.open(path, flags), "rb") as stream:
            actual = os.fstat(stream.fileno())
            if not stat.S_ISREG(actual.st_mode) or not os.path.samestat(expected, actual):
                raise ToolDenied("Workspace file changed during access.")
            data = stream.read(MAX_READ_BYTES + 1)
        if len(data) > MAX_READ_BYTES:
            raise ValueError("File exceeds the 200 KB read limit.")
        try:
            return data.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
        except UnicodeDecodeError:
            raise ValueError("File is not valid UTF-8 text.") from None
    if name == "run_terminal_command":
        if set(arguments) != {"command"} or not isinstance(arguments["command"], list) or not arguments["command"] or not isinstance(arguments["command"][0], str) or not arguments["command"][0] or any(not isinstance(part, str) for part in arguments["command"]):
            raise ValueError("run_terminal_command requires a non-empty argv array of strings.")
        if not request_approval(
            "Execute terminal command: " + json.dumps(arguments["command"], ensure_ascii=False),
            "high",
            config=config,
        ):
            return DeniedToolResult(json.dumps({"cancelled": True, "reason": "High-risk approval not granted."}))
        require_running()
        from .terminal import run_command_capture
        result = run_command_capture(arguments["command"], confirmed=True, cwd=workspace_root(config))
        if result["stopped"]:
            raise EmergencyStop("Terminal command interrupted by emergency STOP.")
        if result["timed_out"]:
            raise RuntimeError("Terminal command timed out.")
        if result.get("exit_code") != 0:
            raise RuntimeError(f"Terminal command failed with exit code {result.get('exit_code')}.")
        return json.dumps(result, ensure_ascii=False)
    if name == "write_text_file":
        if set(arguments) != {"path", "content"} or not isinstance(arguments["content"], str):
            raise ValueError("write_text_file requires path and text content.")
        if len(arguments["content"]) > MAX_WRITE_CHARS:
            raise ValueError("File content exceeds the 100,000-character limit.")
        path = _workspace_path(arguments["path"], must_exist=False)
        if not request_approval(
            "Create new workspace file " + str(path),
            "medium",
            config=config,
        ):
            return DeniedToolResult(json.dumps({"cancelled": True, "reason": "Approval not granted."}))
        require_running()
        _require_current_grant(name)
        if _workspace_path(arguments["path"], must_exist=False) != path:
            raise ToolDenied("Workspace path changed during approval.")
        # O_EXCL prevents a race from overwriting a file created after the path check.
        try:
            descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            raise FileExistsError(f"Refusing to overwrite existing file: {arguments['path']}") from None
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
                stream.write(arguments["content"])
                stream.flush()
                os.fsync(stream.fileno())
        except Exception:
            try:
                path.unlink()
            except OSError:
                pass
            raise
        return json.dumps({"created": str(path.relative_to(workspace_root()))})
    
    if name == "inspect_environment":
        if arguments:
            raise ValueError("inspect_environment takes no arguments.")
        from .environment import detect_environment
        return json.dumps(detect_environment(), ensure_ascii=False)
    if name == "install_dependency":
        if set(arguments) != {"tool"}:
            raise ValueError("install_dependency requires only the tool argument.")
        from .environment import install_dependency
        outcome = install_dependency(arguments["tool"], check_grant=lambda: _require_current_grant(name))
        text = json.dumps(outcome, ensure_ascii=False)
        return DeniedToolResult(text) if outcome.get("cancelled") else text
    if name == "list_installed_skills":
        if arguments:
            raise ValueError("list_installed_skills takes no arguments.")
        from .skills import list_skills
        return json.dumps(list_skills(), ensure_ascii=False)
    if name == "read_installed_skill":
        if set(arguments) != {"name"} or not isinstance(arguments["name"], str):
            raise ValueError("read_installed_skill requires a skill name.")
        from .skills import inspect_installed_skill
        return inspect_installed_skill(arguments["name"])["content"][:MAX_READ_BYTES]
    if name == "install_github_skill":
        if set(arguments) - {"repository_url", "subdirectory"} or not isinstance(arguments.get("repository_url"), str) or not isinstance(arguments.get("subdirectory", ""), str):
            raise ValueError("install_github_skill requires a repository_url and optional subdirectory.")
        if not request_approval("Download and install SKILL.md from " + arguments["repository_url"] + " (contacts GitHub; repository code is not executed)", "high", config=config):
            return DeniedToolResult(json.dumps({"cancelled": True, "reason": "Approval not granted."}))
        _require_current_grant(name)
        from .skills import install_github_skill
        target = install_github_skill(
            arguments["repository_url"], subdirectory=arguments.get("subdirectory", ""),
            approved=True, check_grant=lambda: _require_current_grant(name),
        )
        return json.dumps({"installed": str(target)}, ensure_ascii=False)
    if name == "list_android_devices":
        if arguments:
            raise ValueError("list_android_devices takes no arguments.")
        from .mobile import list_devices
        return json.dumps(list_devices(), ensure_ascii=False)
    if name == "android_device_info":
        if set(arguments) != {"serial"} or not isinstance(arguments["serial"], str):
            raise ValueError("android_device_info requires a device serial.")
        from .mobile import device_info
        return json.dumps(device_info(arguments["serial"]), ensure_ascii=False)
    if name == "android_tap":
        if set(arguments) != {"serial", "x", "y"} or not isinstance(arguments["serial"], str):
            raise ValueError("android_tap requires serial, x, and y.")
        from .mobile import tap
        outcome = tap(arguments["serial"], arguments["x"], arguments["y"])
        text = mobile_result(outcome)
        return DeniedToolResult(text) if outcome == "Cancelled." else text

    raise ValueError(f"Unknown tool: {name}")
