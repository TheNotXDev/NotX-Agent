"""Record CLI tool outcomes without storing arguments or outputs."""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field

from . import conversations

_current: ContextVar[ExecutionJournal | None] = ContextVar("execution_journal", default=None)


@dataclass
class ExecutionJournal:
    conversation_id: str
    message_id: int
    outcomes: list[tuple[str, str]] = field(default_factory=list)

    def start_step(self, tool: str) -> int:
        return conversations.start_tool_step(self.conversation_id, self.message_id, tool)

    def finish_step(self, step: int, tool: str, status: str) -> None:
        conversations.finish_tool_step(self.conversation_id, step, status)
        self.outcomes.append((tool, status))

    def summary(self) -> str:
        return "\n".join(f"  {tool}: {status}" for tool, status in self.outcomes)


@contextmanager
def record_execution(conversation_id: str, message_id: int):
    journal = ExecutionJournal(conversation_id, message_id)
    token = _current.set(journal)
    try:
        yield journal
    finally:
        _current.reset(token)


def current_journal() -> ExecutionJournal | None:
    return _current.get()
