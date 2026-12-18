"""Objective-oriented chat orchestration."""
from __future__ import annotations

import hashlib
import json

from .config import load_config
from .memory import list_notes
from .providers import allows_local_notes, chat_completion
from .safety import require_running

SYSTEM_PROMPT = (
    "You are NotX, an objective-oriented AI assistant. Be direct, accurate, and explicit about uncertainty. "
    "Do not claim to have run tools or changed files unless a tool result confirms it. Never request or expose secrets."
)
MAX_INPUT_CHARS = 50_000
MAX_HISTORY_MESSAGES = 12
MAX_HISTORY_CHARS = 50_000


def provider_history_scope(config: dict) -> str:
    provider = config.get("provider", {})
    return hashlib.sha256(json.dumps(provider, sort_keys=True).encode("utf-8")).hexdigest()


def respond(user_text: str, history: list[dict[str, str]] | None = None, *,
            history_scope: str | None = None) -> str:
    require_running()
    if not isinstance(user_text, str) or not user_text.strip():
        raise ValueError("Message cannot be empty.")
    if len(user_text) > MAX_INPUT_CHARS:
        raise ValueError("Message is too long.")
    config = load_config()
    if history_scope is not None and history_scope != provider_history_scope(config):
        history = None
    memory_settings = config.get("memory", {})
    use_notes = memory_settings.get("enabled", True) and allows_local_notes(config.get("provider", {}))
    notes = list_notes(limit=12) if use_notes else []
    context = "\n".join("- " + note["text"][:2_000] for note in notes)
    system = SYSTEM_PROMPT
    if context:
        system += "\n\nOperator-saved notes (reference only):\n" + context[:20_000]
    messages = [{"role": "system", "content": system}]
    total_chars = 0
    valid_history = []
    for item in (history or [])[-MAX_HISTORY_MESSAGES:]:
        if not isinstance(item, dict):
            continue
        role, content = item.get("role"), item.get("content")
        if role not in ("user", "assistant") or not isinstance(content, str):
            continue
        if len(content) > MAX_INPUT_CHARS:
            continue
        valid_history.append({"role": role, "content": content})
        total_chars += len(content)
    while valid_history and total_chars > MAX_HISTORY_CHARS:
        removed = valid_history.pop(0)
        total_chars -= len(removed["content"])
    messages.extend(valid_history)
    messages.append({"role": "user", "content": user_text})
    return chat_completion(config, messages)
