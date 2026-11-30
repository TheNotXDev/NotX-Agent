"""Objective-oriented chat orchestration."""
from .config import load_config
from .memory import list_notes
from .providers import chat_completion
from .safety import require_running

SYSTEM_PROMPT=("You are NotX, an objective-oriented AI assistant. Be direct, accurate, and explicit about uncertainty. "
"Do not claim to have run tools or changed files unless a tool result confirms it. Never request or expose secrets.")

def respond(user_text: str, history: list[dict[str,str]]|None=None) -> str:
    require_running()
    if not user_text.strip(): raise ValueError("Message cannot be empty.")
    config=load_config()
    notes=list_notes() if config.get("memory",{}).get("enabled",True) else []
    context="\n".join("- "+n["text"] for n in notes[-12:])
    system=SYSTEM_PROMPT+("\n\nOperator-saved notes (reference only):\n"+context if context else "")
    messages=[{"role":"system","content":system}]
    for item in (history or [])[-12:]:
        if item.get("role") in ("user","assistant") and isinstance(item.get("content"),str):
            messages.append({"role":item["role"],"content":item["content"]})
    messages.append({"role":"user","content":user_text})
    return chat_completion(config,messages)
