"""Explicitly registered local tools; model responses cannot invoke them automatically."""
from dataclasses import dataclass
from typing import Callable

@dataclass(frozen=True)
class Tool:
    name:str
    description:str
    requires_confirmation:bool
    handler:Callable[...,str]

_REGISTRY:dict[str,Tool]={}

def register(tool:Tool)->None:
    if not tool.name.isidentifier(): raise ValueError("Tool names must be valid identifiers.")
    if tool.name in _REGISTRY: raise ValueError(f"Tool already registered: {tool.name}")
    _REGISTRY[tool.name]=tool

def list_tools()->list[dict[str,object]]:
    return [{"name":t.name,"description":t.description,"requires_confirmation":t.requires_confirmation} for t in sorted(_REGISTRY.values(),key=lambda x:x.name)]
