"""Operator-controlled access profiles."""
from __future__ import annotations

from .config import load_config, save_config

MODES = {
    "standard": "Basic features and explicitly enabled tools.",
    "custom": "Only integrations individually selected and authorized by the operator.",
    "full": "Broader local system capabilities; use only on a trusted environment.",
}


def set_access_mode(mode: str) -> None:
    if mode not in MODES:
        raise ValueError(f"Unknown access mode: {mode}")
    config = load_config()
    config["access"]["mode"] = mode
    save_config(config)


def current_access_mode() -> str:
    return load_config()["access"].get("mode", "standard")
