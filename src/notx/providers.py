"""Provider configuration primitives.

Network adapters are intentionally kept separate from configuration. No provider
is contacted until a dedicated adapter is configured and invoked.
"""
from __future__ import annotations

from dataclasses import dataclass

BUILTIN_PROVIDERS = ("openai", "anthropic", "xai", "custom", "local")


@dataclass(frozen=True)
class ProviderSettings:
    name: str
    model: str
    base_url: str = ""
    api_key: str = ""


def validate_provider(name: str, model: str, base_url: str = "") -> ProviderSettings:
    normalized = name.strip().lower()
    if normalized not in BUILTIN_PROVIDERS:
        raise ValueError(f"Unsupported provider '{name}'. Choose: {', '.join(BUILTIN_PROVIDERS)}")
    if not model.strip():
        raise ValueError("A model name is required.")
    if normalized == "custom" and not base_url.strip():
        raise ValueError("Custom providers require an API base URL.")
    return ProviderSettings(normalized, model.strip(), base_url.strip())
