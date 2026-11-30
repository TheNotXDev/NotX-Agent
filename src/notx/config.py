"""Local NotX configuration helpers.

Secrets are stored locally with restrictive file permissions where supported.
Never commit the generated config directory.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

CONFIG_DIR = Path(os.environ.get("NOTX_HOME", Path.home() / ".notx"))
CONFIG_FILE = CONFIG_DIR / "config.json"

DEFAULT_CONFIG: dict[str, Any] = {
    "access": {"mode": "standard", "allowed_tools": []},
    "provider": {"name": "none", "base_url": "", "model": "", "api_key": ""},
    "memory": {"enabled": True},
    "safety": {"require_confirmation_for_shell": True},
}


def load_config() -> dict[str, Any]:
    if not CONFIG_FILE.exists():
        return json.loads(json.dumps(DEFAULT_CONFIG))
    try:
        data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        raise RuntimeError(f"Cannot read NotX config at {CONFIG_FILE}: {exc}") from exc
    if not isinstance(data, dict):
        raise RuntimeError("NotX config must contain a JSON object.")
    merged = json.loads(json.dumps(DEFAULT_CONFIG))
    for key, value in data.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key].update(value)
        else:
            merged[key] = value
    return merged


def save_config(config: dict[str, Any]) -> Path:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    try:
        CONFIG_FILE.chmod(0o600)
    except OSError:
        pass
    return CONFIG_FILE
