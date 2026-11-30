"""Operator-controlled access profiles."""
from __future__ import annotations

from .config import load_config, update_config

MODES = {
    "standard": "Basic features and explicitly enabled tools.",
    "custom": "Only integrations individually selected and authorized by the operator.",
    "full": "Broader local system capabilities; use only in a trusted environment.",
}


def set_access_mode(mode: str) -> None:
    if mode not in MODES:
        raise ValueError(f"Unknown access mode: {mode}")

    def apply(config: dict) -> None:
        config.setdefault("access", {})["mode"] = mode
        if mode != "custom":
            config["access"]["allowed_tools"] = []

    update_config(apply)


def current_access_mode() -> str:
    mode = load_config().get("access", {}).get("mode", "standard")
    return mode if mode in MODES else "standard"
