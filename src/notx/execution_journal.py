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
    run_id: str | None = None

    def plan_round(self, names: list[str]) -> list[int]:
        steps = conversations.plan_tool_steps(self.conversation_id, self.message_id, names)
        if self.run_id:
            for name in names:
                conversations.append_run_event(self.run_id, "tool.started", {"tool": name, "status": "running"})
        return steps

    def verify(self) -> None:
        recorded = conversations.verified_step_outcomes(self.conversation_id, self.message_id)
        if self.outcomes != recorded:
            raise RuntimeError("Tool outcomes do not match the saved plan; completion is unverified.")

    def finish_step(self, step: int, tool: str, status: str) -> None:
        conversations.finish_tool_step(self.conversation_id, step, status)
        self.outcomes.append((tool, status))
        if self.run_id:
            event = "tool.completed" if status == "completed" else "tool.failed"
            conversations.append_run_event(self.run_id, event, {"tool": tool, "status": status})

    def summary(self) -> str:
        return "\n".join(f"  {tool}: {status}" for tool, status in self.outcomes)


@contextmanager
def record_execution(conversation_id: str, message_id: int, run_id: str | None = None):
    journal = ExecutionJournal(conversation_id, message_id, run_id=run_id)
    token = _current.set(journal)
    try:
        yield journal
    finally:
        _current.reset(token)


def current_journal() -> ExecutionJournal | None:
    return _current.get()
