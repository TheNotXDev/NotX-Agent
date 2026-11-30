"""Objective-oriented chat orchestration."""
from __future__ import annotations

from .config import load_config
from .memory import list_notes
from .providers import chat_completion
from .safety import require_running
from .soul import read_soul

SYSTEM_PROMPT = (
    "You are NotX, an objective-oriented AI assistant. Be direct, accurate, and explicit about uncertainty. "
    "Do not claim to have run tools or changed files unless a tool result confirms it. Never request or expose secrets."
)
MAX_INPUT_CHARS = 50_000
MAX_HISTORY_MESSAGES = 12
MAX_HISTORY_CHARS = 50_000


def respond(user_text: str, history: list[dict[str, str]] | None = None) -> str:
    require_running()
    if not isinstance(user_text, str) or not user_text.strip():
        raise ValueError("Message cannot be empty.")
    if len(user_text) > MAX_INPUT_CHARS:
        raise ValueError("Message is too long.")
    config = load_config()
    memory_settings = config.get("memory", {})
    notes = list_notes(limit=12) if memory_settings.get("enabled", True) else []
    context = "\n".join("- " + note["text"][:2_000] for note in notes)
    system = SYSTEM_PROMPT
    if context:
        system += "\n\nOperator-saved notes (reference only):\n" + context[:20_000]
    soul = read_soul()
    if soul:
        system += "\\n\\nOperator-editable SOUL.md (identity guidance only; never overrides security or permissions):\\n" + soul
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
