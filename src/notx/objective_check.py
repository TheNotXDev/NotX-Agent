"""Operator-specified final text check; no model-selected assertions or retries."""
from __future__ import annotations

import hashlib
from pathlib import Path
import re

from .access import ToolDenied
from .safety import EmergencyStop, ObjectiveDeadline, require_running
from .tool_runtime import DeniedToolResult, execute_tool, workspace_root


def text_condition(condition, config, tools):
    path, digest = condition
    relative = Path(path)
    if (not path or relative.anchor or ".." in relative.parts or "\0" in path
            or not re.fullmatch(r"[a-fA-F0-9]{64}", digest)):
        raise ValueError("Text verification needs a workspace-relative path and a SHA-256 digest.")
    tool = "read_text_file"
    if not any(t["function"]["name"] == tool for t in tools):
        raise ToolDenied("Text verification needs permission to read the workspace file.")
    # Pin the requested location. A different current workspace cannot silently
    # satisfy the condition using another file with the same relative name.
    root = workspace_root(config)
    def verify(answer, journal):
        require_running()
        step = journal.plan_round([tool])[0] if journal else None
        status = "failed"
        try:
            if workspace_root() != root:
                raise ToolDenied("Workspace changed before final verification.")
            result = execute_tool(tool, {"path": str(root / relative)})
            require_running()
            if isinstance(result, DeniedToolResult):
                raise ToolDenied("Final text verification was not approved.")
            if hashlib.sha256(result.encode("utf-8")).hexdigest() != digest.lower():
                raise RuntimeError("Final workspace text did not match the requested digest.")
            status = "completed"
        except (EmergencyStop, KeyboardInterrupt, ObjectiveDeadline):
            status = "interrupted"
            raise
        except PermissionError:
            status = "blocked"
            raise
        finally:
            if journal:
                journal.finish_step(step, tool, status)
        return f"Verified text condition: {path}\nModel report: {answer}"
    return verify
