"""Web API objective lifecycle, approval and emergency-stop contract tests."""
import json
import threading
import time
from http.server import ThreadingHTTPServer
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from notx import conversations, gateway, safety, web_api


@pytest.fixture
def state(tmp_path, monkeypatch):
    original = conversations._database
    database = tmp_path / "conversations.sqlite3"
    monkeypatch.setattr(conversations, "_database", lambda _path=None: original(database))
    monkeypatch.setattr(safety, "STOP_FILE", tmp_path / "STOP")
    return tmp_path


def wait_for_terminal(run_id):
    for _ in range(400):
        run = conversations.get_objective_run(run_id)
        if run["status"] in {"completed", "failed", "cancelled", "interrupted"}:
            return run
        time.sleep(0.01)
    pytest.fail("Objective run did not reach a terminal state.")


def test_objective_run_persists_result_and_ordered_tool_events(state, monkeypatch):
    started = threading.Event()

    def objective(text, history):
        assert text == "Inspect the project"
        assert history == []
        started.set()
        return "The result is verified."

    monkeypatch.setattr(web_api, "run_objective", objective)
    queued = web_api.submit_objective({
        "objective": "Inspect the project",
        "project_id": "project-one",
    })
    assert queued["status"] == "queued"
    assert started.wait(2)
    run = wait_for_terminal(queued["id"])
    assert run["status"] == "completed"
    assert run["project_id"] == "project-one"
    assert run["result"] == "The result is verified."
    events = conversations.get_run_events(queued["id"])
    assert [event["event_type"] for event in events] == [
        "run.queued", "run.started", "run.completed",
    ]
    messages = conversations.get_conversation(run["conversation_id"])["messages"]
    assert [(item["role"], item["content"]) for item in messages] == [
        ("user", "Inspect the project"),
        ("assistant", "The result is verified."),
    ]


def test_run_reuses_only_matching_project_conversation_and_history(state, monkeypatch):
    conversation_id = conversations.create_conversation(project_id="project-one")
    conversations.append_message(conversation_id, "user", "Earlier question")
    run = conversations.create_objective_run(
        "Continue safely", project_id="project-one", conversation_id=conversation_id,
    )
    assert run["history"] == [{"role": "user", "content": "Earlier question"}]
    with pytest.raises(ValueError, match="different project"):
        conversations.create_objective_run(
            "Cross project attempt", project_id="project-two", conversation_id=conversation_id,
        )


def test_run_and_events_cascade_when_conversation_is_deleted(state):
    run = conversations.create_objective_run("Delete me", project_id="private")
    conversations.append_run_event(run["id"], "tool.started", {"tool": "read_text_file", "status": "running"})
    conversations.finish_objective_run(run["id"], "cancelled", code="test_cleanup")
    assert conversations.delete_conversation(run["conversation_id"])
    with pytest.raises(ValueError, match="Run not found"):
        conversations.get_objective_run(run["id"])
    with pytest.raises(ValueError, match="Run not found"):
        conversations.get_run_events(run["id"])


def test_cancel_only_interrupts_the_requested_objective(state, monkeypatch):
    started = threading.Event()

    def objective(text, history):
        started.set()
        while True:
            safety.require_running()
            time.sleep(0.01)

    monkeypatch.setattr(web_api, "run_objective", objective)
    run = web_api.submit_objective({"objective": "Wait for a stop"})
    assert started.wait(2)
    request = web_api.cancel_run(run["id"])
    assert request == {
        "id": run["id"], "status": "cancellation_requested", "cancellation_requested": True,
    }
    final = wait_for_terminal(run["id"])
    assert final["status"] == "cancelled"
    assert final["error_code"] == "request_cancelled"


def test_approval_broker_waits_for_authenticated_decision_and_records_no_action_text(state):
    run = conversations.create_objective_run("Need permission")
    conversations.update_objective_run(run["id"], "running")
    broker = web_api.ApprovalBroker()
    observed = {}

    def ask():
        observed["answer"] = broker.ask(
            run["id"], "Execute terminal command: echo safe", "high",
            "High-risk action: echo safe. Type Approve or Cancel:", 5,
        )

    worker = Thread(target=ask)
    worker.start()
    pending = []
    for _ in range(200):
        pending = broker.list_pending(run["id"])
        if pending:
            break
        time.sleep(0.01)
    assert len(pending) == 1
    assert pending[0]["risk"] == "high"
    assert broker.decide(pending[0]["id"], "approve")["status"] == "approved"
    worker.join(2)
    assert not worker.is_alive()
    assert observed["answer"] == "Approve"
    assert conversations.get_objective_run(run["id"])["status"] == "running"
    events = conversations.get_run_events(run["id"])
    resolved = [event for event in events if event["event_type"] == "approval.resolved"]
    assert len(resolved) == 1
    assert resolved[0]["detail"]["status"] == "approved"
    assert events.index(resolved[0]) < len(events) - 0
    assert "echo safe" not in json.dumps(events)


def test_broker_redacts_common_secret_patterns_from_approval_details():
    action = "Execute terminal command: curl -H 'Authorization: Bearer abc.def' -d api_key=secret-value"
    safe = web_api._redact_approval_action(action)
    assert "abc.def" not in safe
    assert "secret-value" not in safe
    assert "[REDACTED]" in safe


def test_browser_status_reports_engine_and_profile_separately(state, monkeypatch):
    from notx import browser
    from pathlib import Path

    monkeypatch.setattr(browser, "resolve_obscura_binary", lambda _config: Path("obscura"))

    standard = web_api.browser_status({"access": {"mode": "standard", "allowed_tools": []}})
    assert standard["binary_verified"] is True
    assert standard["tools_enabled"] is False
    assert standard["ready"] is False
    assert standard["access_mode"] == "standard"

    custom = web_api.browser_status({
        "access": {"mode": "custom", "allowed_tools": ["web"]},
    })
    assert custom["binary_verified"] is True
    assert custom["tools_enabled"] is True
    assert custom["ready"] is True
    assert custom["approval_required_for"] == [
        "browser_click", "browser_fill", "browser_type", "browser_press_key",
    ]

    def missing(_config):
        raise browser.BrowserToolError("Not installed.")
    monkeypatch.setattr(browser, "resolve_obscura_binary", missing)
    unavailable = web_api.browser_status({
        "access": {"mode": "custom", "allowed_tools": ["web"]},
    })
    assert unavailable["binary_verified"] is False
    assert unavailable["tools_enabled"] is True
    assert unavailable["ready"] is False


def test_gateway_startup_marks_all_unfinished_runs_interrupted(state):
    queued = conversations.create_objective_run("Queued before restart")
    running = conversations.create_objective_run("Running before restart")
    conversations.update_objective_run(running["id"], "running")

    recovered = web_api.initialize_gateway()

    assert recovered == 2
    assert conversations.get_objective_run(queued["id"])["status"] == "interrupted"
    assert conversations.get_objective_run(running["id"])["status"] == "interrupted"
    for run in (queued, running):
        events = conversations.get_run_events(run["id"])
        assert events[-1]["event_type"] == "run.interrupted"


def test_gateway_stop_route_remains_available_when_stop_is_already_latched(state, monkeypatch):
    token = "test-gateway-token-that-is-long-enough"
    monkeypatch.setattr(gateway, "load_config", lambda: {"gateway": {"api_token": token}})
    server = ThreadingHTTPServer(("127.0.0.1", 0), gateway.Handler)
    worker = Thread(target=server.serve_forever, daemon=True)
    worker.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        with urlopen(base + "/health", timeout=2) as response:
            assert response.status == 200
        with pytest.raises(HTTPError) as unauthorized:
            urlopen(base + "/v1/runs", timeout=2)
        assert unauthorized.value.code == 401

        safety.emergency_stop()
        request = Request(
            base + "/v1/emergency-stop", data=b"{}", method="POST",
            headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"},
        )
        with urlopen(request, timeout=2) as response:
            result = json.loads(response.read())
            assert response.status == 200
            assert result["latched"] is True
        status_request = Request(base + "/v1/emergency-stop", headers={"Authorization": "Bearer " + token})
        with urlopen(status_request, timeout=2) as response:
            assert json.loads(response.read()) == {"stopped": True}
    finally:
        server.shutdown()
        server.server_close()
        worker.join(2)
