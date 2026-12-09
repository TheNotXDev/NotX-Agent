"""Local NotX configuration helpers with private, atomic persistence."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from .storage import atomic_write_text, file_lock, read_json

CONFIG_DIR = Path(os.environ.get("NOTX_HOME") or Path.home() / ".notx").expanduser()
CONFIG_FILE = CONFIG_DIR / "config.json"

DEFAULT_CONFIG: dict[str, Any] = {
    "access": {"mode": "standard", "allowed_tools": []},
    "provider": {"name": "none", "base_url": "", "model": "", "api_key": ""},
    "memory": {"enabled": True},
    "safety": {"require_confirmation_for_shell": True},
    "gateway": {"api_token": ""},
    "browser": {"executable": "", "stealth": False},
    "discord": {"token": "", "allowed_user_ids": [], "allowed_channel_ids": []},
    "telegram": {"token": "", "allowed_user_ids": [], "allowed_chat_ids": []},
    "approval": {"mode": "always_ask"},
}


def _defaults() -> dict[str, Any]:
    return json.loads(json.dumps(DEFAULT_CONFIG))


def _merge(data: dict[str, Any]) -> dict[str, Any]:
    merged = _defaults()
    for key, value in data.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key].update(value)
        else:
            merged[key] = value
    return merged


def load_config() -> dict[str, Any]:
    with file_lock(CONFIG_FILE):
        data = read_json(CONFIG_FILE, {})
    if not isinstance(data, dict):
        raise RuntimeError("NotX config must contain a JSON object.")
    merged = _merge(data)
    for section in ("access", "provider", "memory", "safety", "gateway", "browser", "discord", "telegram", "approval"):
        if not isinstance(merged.get(section), dict):
            raise RuntimeError("NotX config section '" + section + "' must be a JSON object.")
    if not isinstance(merged["memory"].get("enabled"), bool):
        raise RuntimeError("NotX memory.enabled must be a boolean.")
    if not isinstance(merged["browser"].get("executable", ""), str) or not isinstance(merged["browser"].get("stealth", False), bool):
        raise RuntimeError("NotX browser.executable must be text and browser.stealth must be a boolean.")
    approval_mode = merged["approval"].get("mode", "always_ask")
    if approval_mode not in ("always_ask", "always_approval"):
        raise RuntimeError("NotX approval.mode must be always_ask or always_approval.")
    allowed = merged["access"].get("allowed_tools", [])
    if not isinstance(allowed, list) or any(not isinstance(item, str) for item in allowed):
        raise RuntimeError("NotX access.allowed_tools must be a list of tool names.")
    return merged


def save_config(config: dict[str, Any]) -> Path:
    if not isinstance(config, dict):
        raise ValueError("Configuration must be a JSON object.")
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    with file_lock(CONFIG_FILE):
        atomic_write_text(CONFIG_FILE, json.dumps(config, indent=2, ensure_ascii=False) + "\n")
    return CONFIG_FILE


def update_config(mutator) -> dict[str, Any]:
    """Apply a read-modify-write config change under one process-safe lock."""
    if not callable(mutator):
        raise TypeError("mutator must be callable")
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    with file_lock(CONFIG_FILE):
        raw = read_json(CONFIG_FILE, {})
        if not isinstance(raw, dict):
            raise RuntimeError("NotX config must contain a JSON object.")
        config = _merge(raw)
        result = mutator(config)
        if result is not None:
            config = result
        if not isinstance(config, dict):
            raise ValueError("Configuration update must produce a JSON object.")
        atomic_write_text(CONFIG_FILE, json.dumps(config, indent=2, ensure_ascii=False) + "\n")
        return config
