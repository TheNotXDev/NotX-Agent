"""Schema and handler registry for built-in objective tools."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable


@dataclass(frozen=True)
class Tool:
    """Registered tool schema, confirmation metadata and execution callback."""
    name: str
    description: str
    requires_confirmation: bool
    handler: Callable[..., str] | None = None
    schema: dict[str, Any] | None = None


_REGISTRY: dict[str, Tool] = {}


def register(tool: Tool) -> None:
    if not isinstance(tool, Tool) or not tool.name.isidentifier():
        raise ValueError("Tool names must be valid identifiers.")
    existing = _REGISTRY.get(tool.name)
    if existing is not None:
        if existing == tool:
            return
        raise ValueError(f"Tool already registered: {tool.name}")
    _REGISTRY[tool.name] = tool


def register_schema(schema: dict[str, Any], *, requires_confirmation: bool = False, handler: Callable | None = None) -> None:
    """Register the provider-facing schema as the single runtime definition."""
    if not isinstance(schema, dict):
        raise ValueError("Tool schema must be an object.")
    function = schema.get("function")
    if not isinstance(function, dict):
        raise ValueError("Tool schema must contain a function object.")
    name = function.get("name")
    description = function.get("description", "")
    if not isinstance(name, str) or not name.isidentifier():
        raise ValueError("Tool schema has an invalid function name.")
    if not isinstance(description, str):
        raise ValueError("Tool description must be text.")
    existing = _REGISTRY.get(name)
    if existing is not None:
        if existing.schema == schema and existing.handler is handler and existing.requires_confirmation == requires_confirmation:
            return
        raise ValueError(f"Tool already registered with a different schema: {name}")
    _REGISTRY[name] = Tool(
        name=name,
        description=description,
        requires_confirmation=requires_confirmation,
        schema=schema,
        handler=handler,
    )


def get_tool(name: str) -> Tool | None:
    return _REGISTRY.get(name)


def list_tools() -> list[dict[str, object]]:
    return [
        {
            "name": tool.name,
            "description": tool.description,
            "requires_confirmation": tool.requires_confirmation,
        }
        for tool in sorted(_REGISTRY.values(), key=lambda item: item.name)
    ]


def list_schemas() -> list[dict[str, Any]]:
    return [
        tool.schema
        for tool in _REGISTRY.values()
        if tool.schema is not None
    ]
