"""The whole turn shares a deadline; timeout must not latch emergency STOP."""
import sys
import pytest
from notx import agent, safety, providers


def test_expired_provider_response_rejected_and_next_turn_can_run(tmp_path, monkeypatch):
    monkeypatch.setattr(safety, "STOP_FILE", tmp_path / "STOP")
    monkeypatch.setattr(agent, "load_config", lambda: {"memory": {"enabled": False}, "access": {"mode": "standard"}})
    now = [100.0]
    monkeypatch.setattr(safety, "_clock", lambda: now[0])
    def reply(*args):
        now[0] += agent.OBJECTIVE_TIMEOUT_SECONDS + 1
        return {"content": "late response"}
    monkeypatch.setattr(providers, "chat_completion_turn", reply)
    with pytest.raises(safety.ObjectiveDeadline):
        agent.run_objective("summarize")
    monkeypatch.setattr(providers, "chat_completion_turn", lambda *a: {"content": "fresh response"})
    assert agent.run_objective("new request") == "fresh response"


def test_managed_child_terminated_at_outer_deadline(tmp_path, monkeypatch):
    monkeypatch.setattr(safety, "STOP_FILE", tmp_path / "STOP")
    marker = tmp_path / "alive"
    command = [sys.executable, "-c", "import time, pathlib, sys; time.sleep(3); pathlib.Path(sys.argv[1]).touch()", str(marker)]
    children = []
    popen = safety.subprocess.Popen
    def spawn(*args, **kwargs):
        child = popen(*args, **kwargs)
        if args[0] == command:
            children.append(child)
        return child
    monkeypatch.setattr(safety.subprocess, "Popen", spawn)
    monkeypatch.setattr(safety, "_clock", lambda: 2.0 if children else 0.0)
    with pytest.raises(safety.ObjectiveDeadline), safety.objective_deadline(1):
        with safety.objective_deadline(60):
            safety.run_managed_process(command, timeout=10)
    child, = children
    assert child.returncode is not None and child.returncode != 0
    assert not marker.exists()
    safety.require_running()
