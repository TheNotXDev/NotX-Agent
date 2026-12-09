import json
import threading
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from notx import conversations, gateway


@pytest.fixture
def api(tmp_path, monkeypatch):
    database = tmp_path / "web-api.sqlite3"
    original_database = conversations._database

    def isolated_database(path=conversations.DB_PATH):
        return original_database(database)

    monkeypatch.setattr(conversations, "_database", isolated_database)
    monkeypatch.setattr(gateway, "load_config", lambda: {"gateway": {"api_token": "test-local-api-token"}})
    server = ThreadingHTTPServer(("127.0.0.1", 0), gateway.Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        yield base
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


def call(base, path, *, method="GET", payload=None, token="test-local-api-token", timeout=3):
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {}
    if token is not None:
        headers["Authorization"] = "Bearer " + token
    if body is not None:
        headers["Content-Type"] = "application/json"
    request = Request(base + path, data=body, headers=headers, method=method)
    try:
        with urlopen(request, timeout=timeout) as response:
            return response.status, json.loads(response.read())
    except HTTPError as error:
        return error.code, json.loads(error.read())


def test_conversation_api_requires_bearer_token(api):
    status, result = call(api, "/v1/conversations", token=None)
    assert status == 401
    assert result == {"error": "unauthorized"}


def test_conversation_api_create_list_read_and_delete(api):
    status, created = call(
        api, "/v1/conversations", method="POST",
        payload={"title": "NotX Web chat", "project_id": "web-project"},
    )
    assert status == 201
    record = created["data"]
    assert record["title"] == "NotX Web chat"
    assert record["project_id"] == "web-project"
    assert record["messages"] == []

    status, listed = call(api, "/v1/conversations?project_id=web-project&limit=10")
    assert status == 200
    assert [item["id"] for item in listed["data"]] == [record["id"]]

    status, fetched = call(api, "/v1/conversations/" + record["id"])
    assert status == 200
    assert fetched["data"]["id"] == record["id"]

    status, deleted = call(api, "/v1/conversations/" + record["id"], method="DELETE")
    assert status == 200
    assert deleted == {"deleted": True, "id": record["id"]}

    status, missing = call(api, "/v1/conversations/" + record["id"])
    assert status == 404
    assert missing == {"error": "conversation_not_found"}


@pytest.mark.parametrize("payload", [
    {"title": ""},
    {"title": "Valid", "project_id": 4},
    {"title": "Valid", "unexpected": "field"},
])
def test_conversation_api_rejects_invalid_create_payload(api, payload):
    status, _ = call(api, "/v1/conversations", method="POST", payload=payload)
    assert status == 400

def _wait_for_run(api, run_id):
    import time
    for _ in range(300):
        status, payload = call(api, "/v1/runs/" + run_id)
        if status == 200 and payload["run"]["status"] in {"completed", "failed", "cancelled", "interrupted"}:
            return payload["run"]
        time.sleep(0.01)
    pytest.fail("HTTP objective run did not finish.")


def test_objective_api_persists_and_continues_project_scoped_history(api, monkeypatch):
    from notx import web_api

    calls = []

    def objective(text, history):
        calls.append((text, history))
        return "reply: " + text

    monkeypatch.setattr(web_api, "run_objective", objective)
    status, first = call(api, "/v1/objectives", method="POST",
                         payload={"objective": "first goal", "project_id": "project-a"})
    assert status == 202
    conversation_id = first["run"]["conversation_id"]
    first_run = _wait_for_run(api, first["run"]["id"])
    assert first_run["result"] == "reply: first goal"

    status, second = call(api, "/v1/objectives", method="POST",
                          payload={"objective": "continue", "project_id": "project-a",
                                   "conversation_id": conversation_id})
    assert status == 202
    second_run = _wait_for_run(api, second["run"]["id"])
    assert second_run["result"] == "reply: continue"
    assert calls == [
        ("first goal", []),
        ("continue", [{"role": "user", "content": "first goal"},
                      {"role": "assistant", "content": "reply: first goal"}]),
    ]
    status, saved = call(api, "/v1/conversations/" + conversation_id)
    assert status == 200
    assert [(m["role"], m["content"]) for m in saved["data"]["messages"]] == [
        ("user", "first goal"), ("assistant", "reply: first goal"),
        ("user", "continue"), ("assistant", "reply: continue"),
    ]


def test_objective_api_rejects_cross_project_resume_before_execution(api, monkeypatch):
    from notx import web_api
    monkeypatch.setattr(web_api, "run_objective",
                        lambda *_: pytest.fail("cross-project execution must be blocked"))
    status, created = call(api, "/v1/conversations", method="POST",
                           payload={"title": "Private", "project_id": "project-a"})
    assert status == 201
    status, error = call(api, "/v1/objectives", method="POST",
                         payload={"objective": "do not cross projects", "project_id": "project-b",
                                  "conversation_id": created["data"]["id"]})
    assert status == 400
    assert error == {"error": "invalid_request"}

def test_conversation_api_fails_closed_on_malformed_gateway_config(api, monkeypatch):
    monkeypatch.setattr(gateway, "load_config", lambda: {"gateway": None})
    status, result = call(api, "/v1/conversations")
    assert status == 503
    assert result == {"error": "local_storage_unavailable"}

def test_conversation_api_rejects_malformed_json(api):
    request = Request(api + "/v1/conversations", data=b"{ ",
                      headers={"Authorization": "Bearer test-local-api-token",
                               "Content-Type": "application/json"}, method="POST")
    with pytest.raises(HTTPError) as raised:
        urlopen(request, timeout=3)
    assert raised.value.code == 400
    assert json.loads(raised.value.read()) == {"error": "invalid_json"}

def test_browser_readiness_endpoint_is_authenticated_and_reports_profile(api, monkeypatch):
    from pathlib import Path
    from notx import browser, config

    monkeypatch.setattr(browser, "resolve_obscura_binary", lambda _config: Path("obscura"))
    monkeypatch.setattr(config, "load_config", lambda: {
        "access": {"mode": "custom", "allowed_tools": ["web"]},
    })
    status, unauthorized = call(api, "/v1/browser/status", token=None)
    assert status == 401
    assert unauthorized == {"error": "unauthorized"}

    status, ready = call(api, "/v1/browser/status")
    assert status == 200
    assert ready["engine"] == "Obscura"
    assert ready["version"] == "0.2.8"
    assert ready["binary_verified"] is True
    assert ready["tools_enabled"] is True
    assert ready["ready"] is True
    assert ready["access_mode"] == "custom"

    monkeypatch.setattr(config, "load_config", lambda: {
        "access": {"mode": "standard", "allowed_tools": []},
    })
    status, disabled = call(api, "/v1/browser/status")
    assert status == 200
    assert disabled["binary_verified"] is True
    assert disabled["tools_enabled"] is False
    assert disabled["ready"] is False


def test_run_lifecycle_routes_are_authenticated_and_expose_ordered_events(api, monkeypatch):
    from notx import web_api

    monkeypatch.setattr(web_api, "run_objective", lambda text, history: "verified run result")
    status, submitted = call(api, "/v1/objectives", method="POST",
                             payload={"objective": "run this", "project_id": "project-a"},
                             timeout=10)
    assert status == 202
    run_id = submitted["run"]["id"]
    run = _wait_for_run(api, run_id)
    assert run["status"] == "completed"
    status, events = call(api, "/v1/runs/" + run_id + "/events")
    assert status == 200
    assert [event["event_type"] for event in events["events"]] == [
        "run.queued", "run.started", "run.completed",
    ]
    status, unauthorized = call(api, "/v1/runs", token=None)
    assert status == 401
    assert unauthorized == {"error": "unauthorized"}


def test_emergency_stop_http_route_remains_available_after_stop(api, tmp_path, monkeypatch):
    from notx import safety

    monkeypatch.setattr(safety, "STOP_FILE", tmp_path / "STOP")
    safety.emergency_stop()
    status, stopped = call(api, "/v1/emergency-stop", method="POST", payload={})
    assert status == 200
    assert stopped["latched"] is True
    status, current = call(api, "/v1/emergency-stop")
    assert status == 200
    assert current == {"stopped": True}


def test_approval_api_lists_and_resolves_only_pending_operator_requests(api, monkeypatch):
    from threading import Event, Thread
    from notx import conversations, web_api

    run = conversations.create_objective_run("approval route test", project_id="project-a")
    conversations.update_objective_run(run["id"], "running")
    broker = web_api.ApprovalBroker()
    monkeypatch.setattr(web_api, "_APPROVALS", broker)
    observed = {}
    def ask():
        observed["decision"] = broker.ask(run["id"], "run protected action", "high",
                                          "Approve protected action?", 5)
    worker = Thread(target=ask)
    worker.start()
    pending = []
    for _ in range(200):
        status, payload = call(api, "/v1/approvals?run_id=" + run["id"])
        assert status == 200
        pending = payload["approvals"]
        if pending:
            break
        import time
        time.sleep(0.01)
    assert len(pending) == 1
    status, resolved = call(api, "/v1/approvals/" + pending[0]["id"], method="POST",
                            payload={"decision": "approve"})
    assert status == 200
    assert resolved["status"] == "approved"
    worker.join(2)
    assert not worker.is_alive()
    assert observed["decision"] == "Approve"
    assert conversations.get_run_events(run["id"])[-1]["event_type"] == "approval.resolved"


def test_conversation_delete_conflicts_while_an_objective_run_is_active(api):
    status, created = call(api, "/v1/conversations", method="POST",
                           payload={"title": "Active run", "project_id": "project-a"})
    assert status == 201
    conversation_id = created["data"]["id"]
    run = conversations.create_objective_run("active", project_id="project-a",
                                              conversation_id=conversation_id)
    status, error = call(api, "/v1/conversations/" + conversation_id, method="DELETE")
    assert status == 409
    assert error == {"error": "conversation_has_active_runs"}
    conversations.finish_objective_run(run["id"], "cancelled", code="test_cleanup")
    status, deleted = call(api, "/v1/conversations/" + conversation_id, method="DELETE")
    assert status == 200
    assert deleted["deleted"] is True
