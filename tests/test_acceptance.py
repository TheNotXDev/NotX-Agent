"""Integration checks for operator-visible safety and acceptance boundaries."""
import http.client
import json
import os
import socket
import subprocess
import sys
import threading
import time
import warnings
from contextlib import closing, contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from notx import agent, approvals, audit, cli, config, gateway, providers, safety, tool_runtime


@contextmanager
def serving(handler, kind=ThreadingHTTPServer):
    with kind(("127.0.0.1", 0), handler) as server:
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": .02})
        thread.start()
        try:
            yield server
        finally:
            server.shutdown()
            thread.join(3)


@pytest.fixture
def private(tmp_path, monkeypatch):
    from notx import conversations
    original = conversations._database
    monkeypatch.setattr(conversations, "_database", lambda *args: original(tmp_path / "gateway.sqlite3"))
    monkeypatch.setattr(config, "CONFIG_DIR", tmp_path / "state")
    monkeypatch.setattr(config, "CONFIG_FILE", tmp_path / "state" / "config.json")
    monkeypatch.setattr(safety, "STOP_FILE", tmp_path / "STOP")
    return tmp_path


@pytest.mark.parametrize("stop", [True, False])
def test_pending_provider_is_bounded_and_socket_closed(private, stop):
    disconnected = threading.Event()

    class Pending(BaseHTTPRequestHandler):
        def do_POST(self):
            self.rfile.read(int(self.headers["Content-Length"]))
            if stop:
                assert cli.main(["stop"]) == 0
            self.connection.settimeout(6)
            try:
                closed = self.rfile.read(1) == b""
            except (ConnectionResetError, ConnectionAbortedError):
                # Windows may signal a terminated peer as an aborted/reset
                # connection rather than a clean EOF. A timeout is not a close.
                closed = True
            if closed:
                disconnected.set()

    with serving(Pending) as server:
        url = f"http://127.0.0.1:{server.server_port}/v1"
        started = time.monotonic()
        with pytest.raises(RuntimeError, match="stopped" if stop else "timed out|Could not reach"):
            providers._post_json(url, {}, {}, 15 if stop else 2)
        assert time.monotonic() - started < 6
        assert disconnected.wait(3)


def test_verify_cli_and_objective_with_synthetic_tool_provider(private, monkeypatch):
    seen = []
    class Reply(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            seen.append(body)
            message = {"content": "fixture reply"}
            if len(seen) == 2:
                message = {"tool_calls": [{"id":"c1","function":{"name":"list_directory","arguments":"{}"}}]}
            raw = json.dumps({"choices":[{"message":message}]}).encode()
            self.send_response(200)
            self.end_headers()
            self.wfile.write(raw)
    monkeypatch.chdir(private)
    with serving(Reply) as server:
        assert cli.main(["model", "--provider", "local", "--name", "fixture-model",
                         "--base-url", f"http://127.0.0.1:{server.server_port}/v1", "--verify"]) == 0
        assert agent.run_objective("List workspace names") == "fixture reply"
    assert all(body["model"] == "fixture-model" for body in seen)
    assert len(seen) == 3 and seen[-1]["messages"][-1]["role"] == "tool"


def test_stop_then_resume_during_tool_cannot_complete(private, monkeypatch):
    events = []
    monkeypatch.setattr("notx.audit.log_event", lambda name, **kw: events.append(name))
    monkeypatch.setattr(providers, "chat_completion_turn", lambda *a: {
        "tool_calls":[{"name":"list_directory","id":"one","arguments":{}}]})
    def interrupted(*args):
        marker = safety.emergency_stop()
        assert safety.resume(marker)
        return "pretend success"
    monkeypatch.setattr(tool_runtime, "execute_tool", interrupted)
    with pytest.raises(RuntimeError, match="stopped"):
        agent.run_objective("list")
    assert "tool.completed" not in events and "objective.completed" not in events
    assert events[-1] == "objective.failed"
    assert not safety.is_stopped()


def test_interrupted_terminal_result_is_failure(private, monkeypatch):
    config.update_config(lambda c: c["access"].update(mode="full"))
    monkeypatch.setattr(tool_runtime, "request_approval", lambda *a, **kw: True)
    monkeypatch.setattr("notx.terminal.run_command_capture", lambda *a, **kw: {"stopped":True})
    with pytest.raises(RuntimeError, match="STOP"):
        tool_runtime.execute_tool("run_terminal_command", {"command":["unused"]})


def test_revoke_during_write_prompt(private, monkeypatch):
    config.update_config(lambda c: c.update(access={"mode":"custom","allowed_tools":["write_text_file"]},
                                            workspace={"root":str(private)}))
    def revoke(*a, **kw):
        assert cli.main(["acc", "--revoke-tool", "write_text_file"]) == 0
        return True
    monkeypatch.setattr(tool_runtime, "request_approval", revoke)
    with pytest.raises(PermissionError):
        tool_runtime.execute_tool("write_text_file", {"path":"new","content":"no"})
    assert not (private / "new").exists()


def test_failed_access_change_is_atomic(private):
    assert cli.main(["acc", "full", "--allow-tool", "terminal"]) != 0
    assert config.load_config()["access"]["mode"] == "standard"


def test_hidden_input_fallback_preserves_saved_settings(private, monkeypatch):
    def unavailable(prompt):
        warnings.warn("no tty", cli.getpass.GetPassWarning)
        pytest.fail("attempted visible input")
    monkeypatch.setattr(cli.getpass, "getpass", unavailable)
    assert cli.main(["model", "--provider","custom","--name","demo","--base-url","https://example.com/v1"]) != 0
    assert config.load_config()["provider"]["name"] == "none"


def test_high_risk_approval_exact_and_unambiguous():
    def nested(prompt):
        assert not approvals.request_approval("other", "high", config={}, ask=lambda _: "Approve")
        return "approve"
    assert not approvals.request_approval("first", "high", config={}, ask=nested)


def test_memory_setting_fails_closed(private):
    config.update_config(lambda c: c["memory"].update(enabled="false"))
    with pytest.raises(RuntimeError, match="boolean"):
        config.load_config()


@pytest.mark.skipif(os.name != "posix", reason="POSIX process groups")
def test_timeout_when_parent_exits_but_descendant_holds_pipe(private):
    started = time.monotonic()
    child = "import signal,time;signal.signal(signal.SIGTERM,signal.SIG_IGN);time.sleep(15)"
    result = safety.run_managed_process([sys.executable, "-c",
        "import subprocess,sys;subprocess.Popen([sys.executable,'-c',sys.argv[1]])",child],
        timeout=.7, capture_output=True)
    assert result["timed_out"] and result["exit_code"] == 124
    assert time.monotonic() - started < 8


def test_gateway_wire_limits_and_errors(private, monkeypatch):
    config.update_config(lambda c: c["gateway"].update(api_token="unit-token"))
    def unavailable(*a):
        raise PermissionError("private path")
    monkeypatch.setattr(gateway, "run_objective", unavailable)
    with serving(gateway.Handler, gateway.BoundedThreadingHTTPServer) as server:
        def post(messages, token="unit-token", size=None):
            body = json.dumps({"messages":messages})
            headers = {"Authorization":"Bearer "+token}
            if size is not None:
                headers["Content-Length"] = size
            with closing(http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=4)) as c:
                c.request("POST","/v1/chat/completions",body,headers)
                r = c.getresponse()
                return r.status, json.loads(r.read())
        msg = {"role":"user","content":"safe"}
        assert post([msg], token="wrong")[0] == 401
        assert post([msg], token="é")[0] == 401
        assert post([msg], size="1000001")[0] == 413
        assert post([msg]*41)[0] == 400
        assert post([dict(msg, content="x"*50001)])[0] == 400
        assert post([msg]) == (503, {"error":"local_storage_unavailable"})
        safety.emergency_stop()
        assert post([msg])[0] == 503


def test_busy_gateway_closes_extra_connection_then_recovers(monkeypatch):
    entered, release = threading.Event(), threading.Event()
    class Hold(gateway.Handler):
        def do_GET(self):
            entered.set()
            if release.wait(5):
                super().do_GET()
    monkeypatch.setattr(gateway,"MAX_CONCURRENT_REQUESTS",1)
    with serving(Hold, gateway.BoundedThreadingHTTPServer) as server:
        addr = server.server_address
        with socket.create_connection(addr,timeout=3) as first:
            first.sendall(b"GET /health HTTP/1.0\r\n\r\n")
            assert entered.wait(3)
            with socket.create_connection(addr,timeout=3) as extra:
                assert extra.recv(1) == b""
            release.set()
            assert b"200" in first.recv(1024)
        deadline = time.monotonic()+3
        while time.monotonic() < deadline:
            try:
                with closing(http.client.HTTPConnection(*addr,timeout=2)) as c:
                    c.request("GET","/health")
                    assert c.getresponse().status == 200
                    return
            except ConnectionError:
                time.sleep(.02)
        pytest.fail("gateway slot did not recover")


def test_denied_action_ends_objective(private, monkeypatch):
    config.update_config(lambda c: c.update(access={"mode":"full"}, workspace={"root":str(private)}))
    monkeypatch.setattr(tool_runtime, "request_approval", lambda *a, **kw: False)
    turns = iter([{"tool_calls":[{"name":"write_text_file","arguments":{"path":"new","content":"x"}}]}])
    monkeypatch.setattr(providers, "chat_completion_turn", lambda *a: next(turns))
    with pytest.raises(PermissionError, match="approval"):
        agent.run_objective("write example")
    assert not (private / "new").exists()


@pytest.mark.parametrize("operation", ["git", "install", "adb"])
def test_grant_revoked_in_prompt_blocks_process(private, monkeypatch, operation):
    from notx import environment, skills, mobile
    config.update_config(lambda c: c.update(access={"mode":"full"}))
    def revoked(*a, **kw):
        assert cli.main(["acc","standard"]) == 0
        return True
    def unexpected(*a, **kw):
        pytest.fail("spawn after revocation")
    if operation == "git":
        monkeypatch.setattr(tool_runtime, "request_approval", revoked)
        monkeypatch.setattr(skills, "run_managed_process", unexpected)
        call = lambda: tool_runtime.execute_tool("install_github_skill", {"repository_url":"https://github.com/example/demo"})
    elif operation == "install":
        monkeypatch.setattr(environment, "detect_environment", lambda: {"package_manager":"brew","available":{}})
        monkeypatch.setattr(environment, "request_approval", revoked)
        monkeypatch.setattr(environment, "run_managed_process", unexpected)
        call = lambda: tool_runtime.execute_tool("install_dependency", {"tool":"adb"})
    else:
        monkeypatch.setattr(mobile, "_device", lambda s: s)
        monkeypatch.setattr(mobile, "request_approval", revoked)
        monkeypatch.setattr(mobile, "_run", unexpected)
        call = lambda: mobile.tap("fixture",1,2)
    with pytest.raises(PermissionError):
        call()


@pytest.mark.parametrize("operation", ["package", "skill", "adb", "terminal"])
def test_stop_cli_interrupts_active_tool_process(private, monkeypatch, operation):
    from notx import environment, mobile, skills
    ready = private / "ready"
    config.update_config(lambda c: c.update(access={"mode":"full"}, workspace={"root":str(private)}))
    command = [sys.executable, "-c",
               "import pathlib,sys,time;pathlib.Path(sys.argv[1]).touch();time.sleep(12)", str(ready)]
    def fixture_process(original, **kw):
        assert original[0] in ("brew", "git", "fixture-adb")
        return safety.run_managed_process(command, **kw)
    monkeypatch.setattr(tool_runtime,"request_approval",lambda *a,**kw: True)
    if operation == "package":
        monkeypatch.setattr(environment,"detect_environment",lambda: {"package_manager":"brew","available":{}})
        monkeypatch.setattr(environment,"request_approval",lambda *a,**kw: True)
        monkeypatch.setattr(environment,"run_managed_process",fixture_process)
        tool, args = "install_dependency", {"tool":"git"}
    elif operation == "skill":
        monkeypatch.setattr(skills,"run_managed_process",fixture_process)
        tool, args = "install_github_skill", {"repository_url":"https://github.com/example/demo"}
    elif operation == "adb":
        monkeypatch.setattr(mobile,"_adb_path",lambda: "fixture-adb")
        monkeypatch.setattr(mobile,"run_managed_process",fixture_process)
        tool, args = "list_android_devices", {}
    else:
        tool, args = "run_terminal_command", {"command":command}
    def stop():
        deadline = time.monotonic()+8
        while time.monotonic() < deadline and not ready.exists():
            time.sleep(.02)
        if ready.exists():
            cli.main(["stop"])
    thread = threading.Thread(target=stop)
    thread.start()
    try:
        with pytest.raises(safety.EmergencyStop):
            tool_runtime.execute_tool(tool,args)
        assert ready.exists()
    finally:
        thread.join(9)


def test_gateway_objective_stopped_during_provider_request(private):
    class Pending(BaseHTTPRequestHandler):
        def do_POST(self):
            self.rfile.read(int(self.headers["Content-Length"]))
            cli.main(["stop"])
            self.connection.settimeout(5)
            self.rfile.read(1)
    with serving(Pending) as provider, serving(gateway.Handler, gateway.BoundedThreadingHTTPServer) as api:
        config.update_config(lambda c: c.update(gateway={"api_token":"fixture"}, provider={
            "name":"local","model":"fixture","base_url":f"http://127.0.0.1:{provider.server_port}/v1"}))
        with closing(http.client.HTTPConnection(*api.server_address, timeout=6)) as c:
            c.request("POST","/v1/chat/completions",json.dumps({"messages":[{"role":"user","content":"hello"}]}),
                      {"Authorization":"Bearer fixture"})
            r = c.getresponse()
            assert r.status == 503 and "choices" not in json.loads(r.read())


def test_gateway_denied_action_is_generic_403(private, monkeypatch):
    from notx.access import ToolDenied
    config.update_config(lambda c: c["gateway"].update(api_token="unit-token"))
    def denied(*a):
        raise ToolDenied("sensitive detail")
    monkeypatch.setattr(gateway, "run_objective", denied)
    with serving(gateway.Handler) as api, closing(http.client.HTTPConnection(*api.server_address, timeout=3)) as c:
        c.request("POST","/v1/chat/completions",json.dumps({"messages":[{"role":"user","content":"ok"}]}),
                  {"Authorization":"Bearer unit-token"})
        r = c.getresponse()
        assert (r.status,json.loads(r.read())) == (403, {"error":"permission_denied"})


def test_maximum_soul_round_trips(private, monkeypatch):
    from notx import soul
    monkeypatch.setattr(soul, "CONFIG_DIR", private)
    content = "a" * soul.MAX_SOUL_CHARS
    soul.write_local_soul(content)
    assert soul.read_soul() == content


def test_new_grant_cannot_expand_inflight_objective(private, monkeypatch):
    def turn(*args):
        assert cli.main(["acc","full"]) == 0
        return {"tool_calls":[{"id":"one","name":"write_text_file","arguments":{}}]}
    monkeypatch.setattr(providers,"chat_completion_turn",turn)
    monkeypatch.setattr(tool_runtime,"execute_tool",lambda *a: pytest.fail("unadvertised dispatch"))
    with pytest.raises(PermissionError,match="offered"):
        agent.run_objective("inspect")


@pytest.mark.parametrize("url", ["https://localhost:invalid/v1", "https://localhost:65536/v1",
                                 "https://localhost/space here", "https://@localhost/v1"])
def test_invalid_endpoint_not_persisted(private, url):
    assert cli.main(["model","--provider","local","--name","fixture","--base-url",url]) != 0
    assert config.load_config()["provider"]["name"] == "none"


@pytest.mark.parametrize("code", [402, 429])
def test_provider_http_error_hides_body(private, code):
    received = []
    class Refuse(BaseHTTPRequestHandler):
        def do_POST(self):
            self.rfile.read(int(self.headers["Content-Length"]))
            received.append(self.path)
            self.send_response(code)
            self.end_headers()
            self.wfile.write(b"private upstream error body")
    with serving(Refuse) as api, pytest.raises(RuntimeError, match=f"HTTP {code}") as exc:
        providers._post_json(f"http://127.0.0.1:{api.server_port}/v1", {}, {}, 5)
    assert "private" not in str(exc.value)
    assert "quota" in str(exc.value)
    assert received == ["/v1"]


def test_github_grant_revoked_after_clone_is_not_installed(private, monkeypatch):
    from pathlib import Path
    from notx import skills
    config.update_config(lambda c: c.update(access={
        "mode": "custom", "allowed_tools": ["install_github_skill"]}))
    monkeypatch.setattr(tool_runtime, "request_approval", lambda *a, **kw: True)
    monkeypatch.setattr(skills, "SKILLS_DIR", private / "skills")
    def clone(command, **kwargs):
        checkout = Path(command[-1])
        checkout.mkdir()
        (checkout / "SKILL.md").write_text("Fixture", encoding="utf-8")
        assert cli.main(["acc", "--revoke-tool", "install_github_skill"]) == 0
        return {"exit_code": 0, "stopped": False, "timed_out": False}
    monkeypatch.setattr(skills, "run_managed_process", clone)
    with pytest.raises(PermissionError, match="revoked"):
        tool_runtime.execute_tool("install_github_skill", {
            "repository_url": "https://github.com/example/demo"})
    assert not (private / "skills" / "demo").exists()


def test_dependency_stop_during_post_install_detection_is_not_success(private, monkeypatch):
    from notx import environment
    calls = 0
    def detect():
        nonlocal calls
        calls += 1
        if calls == 2:
            marker = safety.emergency_stop()
            assert safety.resume(marker)
        return {"package_manager": "brew", "available": {"git": calls == 2}}
    monkeypatch.setattr(environment, "detect_environment", detect)
    monkeypatch.setattr(environment, "request_approval", lambda *a, **kw: True)
    monkeypatch.setattr(environment, "run_managed_process",
                        lambda *a, **kw: {"exit_code": 0, "stopped": False, "timed_out": False})
    with pytest.raises(safety.EmergencyStop):
        environment.install_dependency("git")


def test_approval_rejects_piped_input(private):
    script = ("from notx.approvals import request_approval;"
              "raise SystemExit(0 if request_approval('test', 'high', config={},"
              " timeout_seconds=1, retries=0) else 1)")
    result = subprocess.run([sys.executable, "-c", script], input=b"Approve\n",
                            capture_output=True, timeout=5)
    assert result.returncode == 1, result.stderr


def test_audit_rejects_free_text_in_allowed_fields(private, monkeypatch):
    from notx import audit
    monkeypatch.setattr(audit, "LOG_DIR", private)
    monkeypatch.setattr(audit, "LOG_FILE", private / "audit.jsonl")
    audit.log_event("tool.failed", tool_name="private text", status="error", error_type="ValueError")
    record = json.loads(audit.LOG_FILE.read_text(encoding="utf-8"))
    assert "tool_name" not in record
    assert record["error_type"] == "ValueError"


@pytest.fixture
def audit_file(tmp_path, monkeypatch):
    directory = tmp_path / "logs"
    path = directory / "events.jsonl"
    monkeypatch.setattr(audit, "LOG_DIR", directory)
    monkeypatch.setattr(audit, "LOG_FILE", path)
    return path


def test_audit_rotation_failure_is_visible_and_bounded(audit_file, caplog, monkeypatch):
    audit.log_event("objective.started")
    initial = audit_file.read_bytes()
    backup = audit_file.with_suffix(".jsonl.1")
    backup.write_bytes(b"previous")
    monkeypatch.setattr(audit, "MAX_LOG_BYTES", len(initial))
    def denied(*args):
        raise OSError("private error detail")
    monkeypatch.setattr(audit.os, "replace", denied)
    audit.log_event("objective.started")
    assert audit_file.read_bytes() == initial
    assert backup.read_bytes() == b"previous"
    assert "audit" in caplog.text.lower() and "private error detail" not in caplog.text


def test_audit_handles_partial_writes(audit_file, monkeypatch):
    original = os.write
    monkeypatch.setattr(audit.os, "write", lambda fd, data: original(fd, data[:9]))
    audit.log_event("objective.started")
    assert json.loads(audit_file.read_bytes())["event"] == "objective.started"


@pytest.mark.skipif(os.name != "posix", reason="requires POSIX terminal line discipline")
@pytest.mark.parametrize("complete", [False, True])
def test_terminal_approval_deadline_and_literal_input(complete):
    import pty
    import select
    import time

    master, slave = pty.openpty()
    code = """from notx.approvals import request_approval
import sys
ok=request_approval('check', 'high', config={}, timeout_seconds=1, retries=0, notify=lambda msg: print(msg, flush=True))
sys.exit(0 if ok else 1)
"""
    process = subprocess.Popen([sys.executable, "-c", code], stdin=slave, stdout=subprocess.PIPE)
    os.close(slave)
    try:
        assert process.stdout is not None
        assert select.select([process.stdout], [], [], 5)[0]
        assert b"Type Approve" in process.stdout.readline()
        start = time.monotonic()
        os.write(master, b"Approve\n" if complete else b"Approve")
        assert process.wait(timeout=4) == (0 if complete else 1)
        assert time.monotonic() - start < 4
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
        process.stdout.close()
        os.close(master)


def test_audit_rolls_back_partial_record_on_error(audit_file, monkeypatch, caplog):
    audit.log_event("objective.started")
    original = audit_file.read_bytes()
    write = os.write
    attempts = 0
    def fail(fd, data):
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            return write(fd, data[:9])
        raise OSError("sensitive error")
    monkeypatch.setattr(audit, "_last_warning", float("-inf"))
    monkeypatch.setattr(audit.os, "write", fail)
    audit.log_event("objective.failed")
    assert audit_file.read_bytes() == original
    assert "audit write failed" in caplog.text and "sensitive error" not in caplog.text


def test_header_deadline_does_not_limit_provider_response(private, monkeypatch):
    import time
    from urllib.request import Request, urlopen
    from notx import gateway
    monkeypatch.setattr(gateway, "CLIENT_IO_TIMEOUT_SECONDS", 0.3)
    monkeypatch.setattr(gateway, "load_config", lambda: {"gateway": {"api_token": "fixture"}})
    def delayed(*args, **kwargs):
        time.sleep(0.6)
        return "ok"
    monkeypatch.setattr(gateway, "run_objective", delayed)
    with gateway.BoundedThreadingHTTPServer(("127.0.0.1", 0), gateway.Handler) as server:
        worker = threading.Thread(target=server.handle_request)
        worker.start()
        try:
            req = Request(f"http://127.0.0.1:{server.server_port}/v1/chat/completions",
                          data=b'{"messages":[{"role":"user","content":"hi"}]}',
                          headers={"Authorization": "Bearer fixture"})
            with urlopen(req, timeout=4) as response:
                assert json.load(response)["choices"][0]["message"]["content"] == "ok"
        finally:
            worker.join(4)
def test_gateway_closes_slow_trickled_headers(monkeypatch):
    import socket
    import threading
    import time
    from http.server import ThreadingHTTPServer
    from notx import gateway

    monkeypatch.setattr(gateway, "CLIENT_IO_TIMEOUT_SECONDS", 0.4)
    server = ThreadingHTTPServer(("127.0.0.1", 0), gateway.Handler)
    thread = threading.Thread(target=server.serve_forever)
    thread.start()
    try:
        with socket.create_connection(("127.0.0.1", server.server_port), timeout=2) as sock:
            sock.sendall(b"GET /health HTTP/1.1\r\nHost:")
            try:
                for _ in range(5):
                    time.sleep(.1)
                    sock.sendall(b"x")
                sock.sendall(b"\r\n\r\n")
                response = sock.recv(4096)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                response = b""
            assert response == b"", "gateway responded instead of closing the overdue connection"
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def test_adb_discovery_parses_complete_device_table(private, monkeypatch):
    from notx import mobile
    monkeypatch.setattr(mobile, "_authorized", lambda: {})
    monkeypatch.setattr(mobile, "_adb_path", lambda: "adb")
    result = {"stopped": False, "timed_out": False, "exit_code": 0, "truncated": False,
              "output": "* daemon not running\n* daemon started\nList of devices attached\n"}
    monkeypatch.setattr(mobile, "run_managed_process", lambda *a, **kw: result)
    assert mobile.list_devices() == []
    result["output"] += "abc123\tdevice\n"
    assert mobile.list_devices() == [{"serial": "abc123", "state": "device"}]
    result["truncated"] = True
    with pytest.raises(RuntimeError, match="incomplete"):
        mobile.list_devices()
    result.update(output="unexpected output", truncated=False)
    with pytest.raises(RuntimeError, match="table"):
        mobile.list_devices()


def test_late_stop_cleans_up_after_leader_exit(private, monkeypatch):
    class Finished:
        stdout = None
        def poll(self): return 0
        def wait(self): return 0
    child = Finished()
    checks = iter([False, False, True])
    cleanup = []
    monkeypatch.setattr(safety, "is_stopped", lambda: next(checks))
    from contextlib import nullcontext
    monkeypatch.setattr(safety, "managed_child", lambda *a, **kw: nullcontext(child))
    monkeypatch.setattr(safety, "_terminate_process_tree", cleanup.append)
    assert safety.run_managed_process(["unused"], timeout=5)["exit_code"] == 130
    assert cleanup == [child]


def test_stop_at_final_round_boundary_is_reported_as_stop(private, monkeypatch):
    monkeypatch.setattr(agent, "MAX_TOOL_ROUNDS", 1)
    monkeypatch.setattr(providers, "chat_completion_turn", lambda *a: {
        "tool_calls": [{"name": "list_directory", "id": "one", "arguments": {}}]})
    monkeypatch.setattr(tool_runtime, "execute_tool", lambda *a: "ok")
    events = []
    def record(name, **kwargs):
        events.append(name)
        if name == "tool.completed":
            safety.emergency_stop()
    monkeypatch.setattr(audit, "log_event", record)
    with pytest.raises(safety.EmergencyStop):
        agent.run_objective("list")
    assert "objective.limited" not in events
