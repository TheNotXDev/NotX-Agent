"""Operator-controlled access profiles."""
from __future__ import annotations

from .config import load_config, update_config

class ToolDenied(PermissionError):
    """The operator or access profile denied this action."""


MODES = {
    "standard": "Basic features and explicitly enabled tools.",
    "custom": "Only integrations individually selected and authorized by the operator.",
    "full": "Broader local system capabilities; use only in a trusted environment.",
}


def set_access_mode(mode: str) -> None:
    if mode not in MODES:
        raise ValueError(f"Unknown access mode: {mode}")

    def apply(config: dict) -> None:
        access = config.setdefault("access", {})
        if not isinstance(access, dict):
            raise RuntimeError("Access configuration must be a JSON object.")
        access["mode"] = mode
        if mode != "custom":
            access["allowed_tools"] = []

    update_config(apply)


def current_access_mode() -> str:
    access = load_config().get("access", {})
    if not isinstance(access, dict):
        return "standard"
    mode = access.get("mode", "standard")
    return mode if isinstance(mode, str) and mode in MODES else "standard"


def tool_is_allowed(config: dict, tool_name: str) -> bool:
    """Fail closed when access settings are malformed."""
    access = config.get("access", {})
    if not isinstance(access, dict):
        return False
    mode = access.get("mode", "standard")
    if mode == "full":
        return True
    if mode != "custom":
        return False
    allowed = access.get("allowed_tools", [])
    return isinstance(allowed, list) and all(
        isinstance(item, str) for item in allowed
    ) and tool_name in allowed
