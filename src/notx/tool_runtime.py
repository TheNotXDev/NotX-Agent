"""Permission-enforced built-in tools for the NotX objective loop."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from .approvals import request_approval
from .config import load_config
from .safety import require_running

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
]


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
        return TOOL_SCHEMAS[:]
    if mode == "custom":
        names = set(allowed) if isinstance(allowed, list) else set()
        return [
            schema for schema in TOOL_SCHEMAS
            if (("terminal" if schema["function"]["name"] == "run_terminal_command" else schema["function"]["name"]) in names)
        ]
    # Standard is intentionally read-only.
    return [schema for schema in TOOL_SCHEMAS if schema["function"]["name"] in ("list_directory", "read_text_file")]


def execute_tool(name: str, arguments: dict[str, Any]) -> str:
    require_running()
    if not isinstance(arguments, dict):
        raise ValueError("Tool arguments must be a JSON object.")
    config = load_config()
    if name not in {item["function"]["name"] for item in available_tools(config)}:
        raise PermissionError(f"Tool is not enabled by the current access profile: {name}")
    if name == "list_directory":
        if set(arguments) - {"path"}:
            raise ValueError("Unexpected list_directory argument.")
        path = _workspace_path(arguments.get("path", "."), must_exist=True)
        if not path.is_dir():
            raise ValueError("Requested path is not a directory.")
        entries = []
        for entry in sorted(path.iterdir(), key=lambda item: item.name.casefold())[:MAX_DIRECTORY_ENTRIES]:
            entries.append({"name": entry.name, "type": "symlink" if entry.is_symlink() else "directory" if entry.is_dir() else "file"})
        return json.dumps({"path": str(path.relative_to(workspace_root())), "entries": entries})
    if name == "read_text_file":
        if set(arguments) != {"path"}:
            raise ValueError("read_text_file requires only the path argument.")
        path = _workspace_path(arguments["path"], must_exist=True)
        if not path.is_file() or path.is_symlink():
            raise ValueError("Only regular workspace files can be read.")
        if path.stat().st_size > MAX_READ_BYTES:
            raise ValueError("File exceeds the 200 KB read limit.")
        try:
            return path.read_text(encoding="utf-8")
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
            return json.dumps({"cancelled": True, "reason": "High-risk approval not granted."})
        require_running()
        from .terminal import run_command_capture
        result = run_command_capture(arguments["command"], confirmed=True, cwd=workspace_root(config))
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
            return json.dumps({"cancelled": True, "reason": "Approval not granted."})
        require_running()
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
    raise ValueError(f"Unknown tool: {name}")
