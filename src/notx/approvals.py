"""Operator approval policy. High-risk actions always require explicit approval."""
from __future__ import annotations

from typing import Callable

VALID_MODES = ("always_ask", "always_approval")
VALID_RISKS = ("low", "medium", "high", "critical")


def approval_mode(config: dict) -> str:
    section = config.get("approval", {})
    mode = section.get("mode", "always_ask") if isinstance(section, dict) else "always_ask"
    return mode if mode in VALID_MODES else "always_ask"


def set_approval_mode(mode: str) -> None:
    if mode not in VALID_MODES:
        raise ValueError("Approval mode must be always_ask or always_approval.")
    from .config import update_config
    update_config(lambda cfg: cfg.update({"approval": {"mode": mode}}))


def requires_approval(config: dict, risk: str) -> bool:
    if risk not in VALID_RISKS:
        raise ValueError(f"Unknown action risk: {risk}")
    # High and critical actions never inherit blanket approval.
    if risk in ("high", "critical"):
        return True
    return approval_mode(config) == "always_ask"


def request_approval(
    action: str,
    risk: str,
    *,
    config: dict,
    ask: Callable[[str], str] = input,
) -> bool:
    """Ask for explicit approval. The caller supplies an interactive prompt.

    Timeout/retry scheduling is deliberately handled by the interface layer;
    non-interactive callers must not interpret missing input as consent.
    """
    if not action.strip():
        raise ValueError("An action description is required.")
    if risk not in VALID_RISKS:
        raise ValueError(f"Unknown action risk: {risk}")
    if not requires_approval(config, risk):
        return True
    if risk in ("high", "critical"):
        response = ask(f"High-risk action: {action}\nType Approve or Cancel: ").strip().casefold()
        return response == "approve"
    response = ask(f"Approve action: {action} [y/N]: ").strip().casefold()
    return response in ("y", "yes")
