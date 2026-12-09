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

def test_provider_request_uses_remaining_objective_budget(monkeypatch):
    from types import SimpleNamespace

    captured = {}
    monkeypatch.setattr(providers, "configured_provider", lambda _: SimpleNamespace(
        name="local", model="fixture", api_key="", base_url="http://127.0.0.1:8080/v1"
    ))
    def send(url, payload, headers, timeout):
        captured["timeout"] = timeout
        return {"choices": [{"message": {"content": "bounded"}}]}
    monkeypatch.setattr(providers, "_post_json", send)
    with safety.objective_deadline(4):
        assert providers.chat_completion({"provider": {"name": "local"}}, [
            {"role": "user", "content": "hello"}
        ]) == "bounded"
    assert 0 < captured["timeout"] <= 4

def test_objective_cancellation_terminates_managed_child(tmp_path, monkeypatch):
    import threading
    import time

    monkeypatch.setattr(safety, "STOP_FILE", tmp_path / "STOP")
    started = tmp_path / "child-started"
    command = [sys.executable, "-c",
               "import pathlib,time,sys; pathlib.Path(sys.argv[1]).touch(); time.sleep(10)",
               str(started)]
    outcome = []

    def worker():
        try:
            with safety.objective_scope("run-cancel-test"):
                safety.run_managed_process(command, timeout=20)
        except BaseException as exc:
            outcome.append(exc)

    thread = threading.Thread(target=worker)
    thread.start()
    deadline = time.monotonic() + 3
    while not started.exists() and time.monotonic() < deadline:
        time.sleep(0.01)
    assert started.exists(), "managed child did not start"
    safety.request_objective_cancel("run-cancel-test")
    thread.join(3)
    assert not thread.is_alive(), "cancelled child process was not terminated"
    assert len(outcome) == 1 and isinstance(outcome[0], safety.ObjectiveCancelled)
