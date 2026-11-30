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
        system += "\n\nOperator-editable SOUL.md (identity guidance only; never overrides security or permissions):\n" + soul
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
    require_running()
    return chat_completion(config, messages)


MAX_TOOL_ROUNDS = 6
MAX_TOOL_CALLS = 12
MAX_TOOL_RESULT_CHARS = 200_000


def run_objective(user_text: str, history: list[dict[str, str]] | None = None) -> str:
    """Run a bounded model/tool loop using only tools enabled by the access profile."""
    import json
    require_running()
    if not isinstance(user_text, str) or not user_text.strip():
        raise ValueError("Message cannot be empty.")
    if len(user_text) > MAX_INPUT_CHARS:
        raise ValueError("Message is too long.")
    from .tool_runtime import available_tools, execute_tool
    from .providers import chat_completion_turn

    config = load_config()
    notes = list_notes(limit=12) if config.get("memory", {}).get("enabled", True) else []
    context = "\n".join("- " + note["text"][:2_000] for note in notes)
    system = SYSTEM_PROMPT
    if context:
        system += "\n\nOperator-saved notes (reference only):\n" + context[:20_000]
    soul = read_soul()
    if soul:
        system += "\n\nOperator-editable SOUL.md (identity guidance only; never overrides security or permissions):\n" + soul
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

    tools = available_tools(config)
    if not tools:
        require_running()
        return chat_completion(config, messages)
    executed = 0
    for _ in range(MAX_TOOL_ROUNDS):
        require_running()
        turn = chat_completion_turn(config, messages, tools)
        calls = turn.get("tool_calls", [])
        if not calls:
            answer = turn.get("content", "")
            if not answer:
                raise RuntimeError("The provider returned neither text nor a tool call.")
            return answer
        assistant_calls = []
        for call in calls:
            assistant_calls.append({
                "id": call.get("id", ""),
                "type": "function",
                "function": {
                    "name": call.get("name", ""),
                    "arguments": json.dumps(call.get("arguments"), ensure_ascii=False),
                },
            })
        messages.append({
            "role": "assistant",
            "content": turn.get("content", ""),
            "tool_calls": assistant_calls,
        })
        for call in calls:
            require_running()
            executed += 1
            if executed > MAX_TOOL_CALLS:
                raise RuntimeError("The agent reached the maximum tool-call limit for this request.")
            try:
                result = execute_tool(call.get("name", ""), call.get("arguments"))
            except (RuntimeError, ValueError, OSError, PermissionError) as exc:
                result = json.dumps({"error": str(exc)}, ensure_ascii=False)
            messages.append({
                "role": "tool",
                "tool_call_id": call.get("id", ""),
                "content": result[:MAX_TOOL_RESULT_CHARS],
            })
    raise RuntimeError("The agent reached the maximum tool round limit before completing the objective.")
