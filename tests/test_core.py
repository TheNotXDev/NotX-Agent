import json
import pytest

from notx.access import current_access_mode, set_access_mode
from notx.config import load_config, save_config
from notx.memory import add_note, list_notes
from notx.providers import chat_completion, validate_provider


def test_default_config_and_access(tmp_path, monkeypatch):
    monkeypatch.setattr("notx.config.CONFIG_DIR", tmp_path)
    monkeypatch.setattr("notx.config.CONFIG_FILE", tmp_path / "config.json")
    assert current_access_mode() == "standard"
    set_access_mode("custom")
    assert current_access_mode() == "custom"


def test_provider_validation():
    settings = validate_provider("openai", "some-model")
    assert settings.name == "openai"
    assert settings.model == "some-model"


def test_custom_provider_requires_url():
    with pytest.raises(ValueError, match="base URL"):
        validate_provider("custom", "model")


def test_unknown_provider_rejected():
    with pytest.raises(ValueError, match="Unsupported provider"):
        validate_provider("google", "model")


def test_memory_persists(tmp_path, monkeypatch):
    monkeypatch.setattr("notx.memory.CONFIG_DIR", tmp_path)
    monkeypatch.setattr("notx.memory.MEMORY_FILE", tmp_path / "memory.json")
    add_note("test note")
    assert list_notes()[0]["text"] == "test note"


def test_openai_compatible_provider(monkeypatch):
    from notx import providers
    seen = {}
    def fake_post(url, payload, headers, timeout):
        seen.update(url=url, payload=payload, headers=headers)
        return {"choices": [{"message": {"content": "hello from model"}}]}
    monkeypatch.setattr(providers, "_post_json", fake_post)
    result = chat_completion(
        {"provider": {"name": "openai", "model": "test-model", "api_key": "secret"}},
        [{"role": "user", "content": "hello"}],
    )
    assert result == "hello from model"
    assert seen["url"] == "https://api.openai.com/v1/chat/completions"
    assert seen["headers"]["Authorization"] == "Bearer secret"


def test_anthropic_provider(monkeypatch):
    from notx import providers
    seen = {}
    def fake_post(url, payload, headers, timeout):
        seen.update(url=url, payload=payload, headers=headers)
        return {"content": [{"type": "text", "text": "anthropic reply"}]}
    monkeypatch.setattr(providers, "_post_json", fake_post)
    result = chat_completion(
        {"provider": {"name": "anthropic", "model": "claude-test", "api_key": "secret"}},
        [{"role": "system", "content": "Be concise"}, {"role": "user", "content": "hi"}],
    )
    assert result == "anthropic reply"
    assert seen["headers"]["x-api-key"] == "secret"
    assert seen["payload"]["system"] == "Be concise"


def test_safety_stop_blocks_requests(tmp_path, monkeypatch):
    from notx import safety
    monkeypatch.setattr(safety, "STOP_FILE", tmp_path / "STOP")
    safety.emergency_stop()
    assert safety.is_stopped()
    with pytest.raises(RuntimeError, match="stopped"):
        safety.require_running()
    safety.resume()
    safety.require_running()


def test_tool_registry_lists_registered_tools():
    from notx.tools import Tool, list_tools, register
    register(Tool("test_tool_for_registry", "test only", True, lambda: "ok"))
    assert any(item["name"] == "test_tool_for_registry" for item in list_tools())


def test_doctor_reports_platform_and_stop_state():
    from notx.doctor import run_diagnostics
    results = run_diagnostics()
    names = {name for name, _, _ in results}
    assert {"Python", "Platform", "Config directory", "Configuration", "AI provider", "Emergency stop"} <= names


def test_cli_help_and_unknown_provider():
    from notx.cli import main
    with pytest.raises(SystemExit) as exc:
        main(["--help"])
    assert exc.value.code == 0
    assert main(["model", "--provider", "openai"]) == 2


def test_terminal_requires_explicit_access(monkeypatch, capsys):
    from notx import cli
    monkeypatch.setattr(cli, "load_config", lambda: {"access": {"mode": "standard", "allowed_tools": []}})
    monkeypatch.setattr(cli, "require_running", lambda: None)
    assert cli.main(["terminal", "--", "echo", "blocked"]) == 2
    assert "Terminal access is disabled" in capsys.readouterr().err


def test_custom_access_can_allow_terminal_with_confirmation(monkeypatch):
    from notx import cli
    cfg = {"access": {"mode": "custom", "allowed_tools": ["terminal"]}}
    monkeypatch.setattr(cli, "load_config", lambda: cfg)
    monkeypatch.setattr("notx.access.load_config", lambda: cfg)
    monkeypatch.setattr(cli, "require_running", lambda: None)
    monkeypatch.setattr("builtins.input", lambda _: "n")
    monkeypatch.setattr("notx.approvals._readline_timeout", lambda _: "n")
    assert cli.main(["terminal", "--", "echo", "hello"]) == 1


def test_terminal_runner_returns_command_exit_code():
    import sys
    from notx import terminal
    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setattr(terminal, "load_config", lambda: {"access": {"mode": "full"}})
    try:
        assert terminal.run_command([sys.executable, "-c", "raise SystemExit(7)"], confirmed=True) == 7
    finally:
        monkeypatch.undo()


def test_terminal_runner_obeys_emergency_stop(monkeypatch):
    import sys
    from notx import terminal
    monkeypatch.setattr(terminal, "load_config", lambda: {"access": {"mode": "full"}})
    monkeypatch.setattr(terminal, "is_stopped", lambda: True)
    with pytest.raises(RuntimeError, match="stopped"):
        terminal.run_command([sys.executable, "-c", "import time; time.sleep(10)"], confirmed=True)


def test_config_updates_are_serialized(tmp_path, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from notx.config import update_config

    monkeypatch.setattr("notx.config.CONFIG_DIR", tmp_path)
    monkeypatch.setattr("notx.config.CONFIG_FILE", tmp_path / "config.json")

    def add_value(value):
        update_config(lambda cfg: cfg.setdefault("values", []).append(value))

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(add_value, range(40)))

    assert sorted(load_config()["values"]) == list(range(40))


def test_memory_concurrent_writers_do_not_lose_notes(tmp_path, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor

    monkeypatch.setattr("notx.memory.CONFIG_DIR", tmp_path)
    monkeypatch.setattr("notx.memory.MEMORY_FILE", tmp_path / "memory.json")

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(add_note, [f"note-{i}" for i in range(40)]))

    assert len(list_notes()) == 40


def test_provider_url_rejects_credentials_and_remote_http():
    with pytest.raises(ValueError, match="credentials"):
        validate_provider("custom", "model", "https://user:pass@example.com/v1")
    with pytest.raises(ValueError, match="HTTPS"):
        validate_provider("custom", "model", "http://example.com/v1")


def test_provider_redirect_is_rejected_and_body_is_hidden(monkeypatch):
    import urllib.error
    from notx import providers

    class FakeOpener:
        def open(self, request, timeout):
            raise urllib.error.HTTPError(
                request.full_url, 302, "Found",
                {"Location": "https://attacker.example/steal"}, None,
            )

    monkeypatch.setattr(providers.urllib.request, "build_opener", lambda *args: FakeOpener())
    with pytest.raises(RuntimeError, match="redirected") as exc:
        providers._send_http(
            "https://provider.example/v1/chat/completions",
            {"model": "test"},
            {"Authorization": "Bearer secret"},
            2,
        )
    assert "attacker" not in str(exc.value)
    assert "secret" not in str(exc.value)


def test_doctor_treats_missing_provider_as_optional(tmp_path, monkeypatch):
    from notx.doctor import run_diagnostics

    monkeypatch.setattr("notx.config.CONFIG_DIR", tmp_path)
    monkeypatch.setattr("notx.config.CONFIG_FILE", tmp_path / "config.json")
    monkeypatch.setattr("notx.doctor.CONFIG_DIR", tmp_path)
    monkeypatch.setattr("notx.doctor.CONFIG_FILE", tmp_path / "config.json")
    checks = {name: (ok, detail) for name, ok, detail in run_diagnostics()}
    assert checks["AI provider"][0] is True
    assert "optional" in checks["AI provider"][1]


def test_gateway_forwards_previous_chat_history(monkeypatch, tmp_path):
    import http.client
    import json
    import threading
    from http.server import ThreadingHTTPServer
    from notx import gateway

    from notx import conversations
    original = conversations._database
    monkeypatch.setattr(conversations, "_database", lambda *args: original(tmp_path / "history.sqlite3"))
    captured = {}
    monkeypatch.setattr(gateway, "load_config", lambda: {"gateway": {"api_token": "test-token"}})
    monkeypatch.setattr(gateway, "require_running", lambda: None)

    def fake_objective(text, history):
        captured["text"] = text
        captured["history"] = history
        return "reply"

    monkeypatch.setattr(gateway, "run_objective", fake_objective)
    server = ThreadingHTTPServer(("127.0.0.1", 0), gateway.Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=3)
        body = json.dumps({"messages": [
            {"role": "user", "content": "first"},
            {"role": "assistant", "content": "answer"},
            {"role": "user", "content": "follow up"},
        ]})
        connection.request(
            "POST", "/v1/chat/completions", body,
            {"Authorization": "Bearer test-token", "Content-Type": "application/json"},
        )
        response = connection.getresponse()
        payload = json.loads(response.read())
        connection.close()
        assert response.status == 200
        assert payload["choices"][0]["message"]["content"] == "reply"
        run_id = response.getheader("X-NotX-Run-ID")
        assert conversations.get_conversation(run_id)["messages"][-1]["content"] == "completed"
        assert captured["text"] == "follow up"
        assert captured["history"] == [
            {"role": "user", "content": "first"},
            {"role": "assistant", "content": "answer"},
        ]
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)



def test_memory_search_delete_and_clear(tmp_path, monkeypatch):
    from notx.memory import clear_notes, delete_note, search_notes

    monkeypatch.setattr("notx.memory.CONFIG_DIR", tmp_path)
    monkeypatch.setattr("notx.memory.MEMORY_FILE", tmp_path / "memory.json")
    add_note("Alpha project")
    add_note("Beta project")
    assert [item["text"] for item in search_notes("ALPHA")] == ["Alpha project"]
    assert delete_note(1)["text"] == "Alpha project"
    assert len(list_notes()) == 1
    assert clear_notes() == 1
    assert list_notes() == []


def test_memory_zero_limit_returns_empty(tmp_path, monkeypatch):
    monkeypatch.setattr("notx.memory.CONFIG_DIR", tmp_path)
    monkeypatch.setattr("notx.memory.MEMORY_FILE", tmp_path / "memory.json")
    add_note("keep")
    assert list_notes(0) == []



def test_terminal_runner_rejects_missing_confirmation(monkeypatch):
    from notx import terminal

    monkeypatch.setattr(terminal, "load_config", lambda: {"access": {"mode": "full"}})
    with pytest.raises(PermissionError, match="confirmation"):
        terminal.run_command(["echo", "unsafe"])


def test_custom_terminal_permission_fails_closed_for_string_allowlist(monkeypatch):
    from notx.access import tool_is_allowed
    assert not tool_is_allowed(
        {"access": {"mode": "custom", "allowed_tools": "notterminal"}},
        "terminal",
    )
    assert not tool_is_allowed(
        {"access": {"mode": "custom", "allowed_tools": ["terminal", 7]}},
        "terminal",
    )
    assert tool_is_allowed(
        {"access": {"mode": "custom", "allowed_tools": ["terminal"]}},
        "terminal",
    )


def test_config_rejects_malformed_access_allowlist(tmp_path, monkeypatch):
    from notx.config import load_config
    monkeypatch.setattr("notx.config.CONFIG_DIR", tmp_path)
    monkeypatch.setattr("notx.config.CONFIG_FILE", tmp_path / "config.json")
    (tmp_path / "config.json").write_text(
        json.dumps({"access": {"mode": "custom", "allowed_tools": "notterminal"}}),
        encoding="utf-8",
    )
    with pytest.raises(RuntimeError, match="allowed_tools"):
        load_config()


def test_provider_endpoint_rejects_query_and_fragment():
    with pytest.raises(ValueError, match="valid HTTP"):
        validate_provider("custom", "model", "https://example.com/v1?token=oops")
    with pytest.raises(ValueError, match="valid HTTP"):
        validate_provider("custom", "model", "https://example.com/v1#fragment")


def test_provider_response_size_is_bounded(monkeypatch):
    from notx import providers

    class FakeResponse:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def read(self, limit):
            return b"x" * limit

    class FakeOpener:
        def open(self, request, timeout):
            return FakeResponse()

    monkeypatch.setattr(providers.urllib.request, "build_opener", lambda *args: FakeOpener())
    with pytest.raises(RuntimeError, match="2 MB"):
        providers._send_http("https://example.com/v1", {}, {}, 5)


def test_terminal_runner_rejects_malformed_allowlist(monkeypatch):
    from notx import terminal
    monkeypatch.setattr(
        terminal,
        "load_config",
        lambda: {"access": {"mode": "custom", "allowed_tools": "notterminal"}},
    )
    with pytest.raises(PermissionError, match="not authorized"):
        terminal.run_command(["echo", "blocked"], confirmed=True)


def test_memory_enforces_note_count_and_text_limits(tmp_path, monkeypatch):
    from notx import memory
    monkeypatch.setattr("notx.memory.CONFIG_DIR", tmp_path)
    monkeypatch.setattr("notx.memory.MEMORY_FILE", tmp_path / "memory.json")
    monkeypatch.setattr(memory, "MAX_NOTES", 1)
    add_note("first")
    with pytest.raises(RuntimeError, match="Memory is full"):
        add_note("second")
    with pytest.raises(ValueError, match="10,000"):
        add_note("x" * 10_001)


def test_gateway_rejects_non_loopback_and_invalid_port():
    from notx.gateway import serve
    with pytest.raises(RuntimeError, match="localhost-only"):
        serve("0.0.0.0", 8765)
    with pytest.raises(ValueError, match="Port"):
        serve("127.0.0.1", 0)


def test_gateway_server_limits_concurrent_connections():
    from notx.gateway import BoundedThreadingHTTPServer, MAX_CONCURRENT_REQUESTS
    import threading
    server = BoundedThreadingHTTPServer(("127.0.0.1", 0), __import__("notx.gateway", fromlist=["Handler"]).Handler)
    try:
        assert isinstance(server._request_slots, threading.BoundedSemaphore)
        assert MAX_CONCURRENT_REQUESTS == 16
    finally:
        server.server_close()


def test_terminal_runtime_aliases_are_available():
    from notx.cli import _parser
    parser = _parser()
    assert parser.parse_args(["run"]).command == "run"
    assert parser.parse_args(["start"]).command == "start"
    assert parser.parse_args(["chat"]).command == "chat"


def test_discord_settings_requires_explicit_user_allowlist(monkeypatch):
    from notx import discord_bot
    monkeypatch.setattr(discord_bot, "load_config", lambda: {
        "discord": {"token": "test-token", "allowed_user_ids": [], "allowed_channel_ids": []}
    })
    monkeypatch.delenv("NOTX_DISCORD_TOKEN", raising=False)
    with pytest.raises(RuntimeError, match="allowed Discord user ID"):
        discord_bot._discord_settings()


def test_discord_settings_reads_token_and_numeric_allowlists(monkeypatch):
    from notx import discord_bot
    monkeypatch.setattr(discord_bot, "load_config", lambda: {
        "discord": {
            "token": "saved-token",
            "allowed_user_ids": [12345],
            "allowed_channel_ids": [67890],
        }
    })
    monkeypatch.delenv("NOTX_DISCORD_TOKEN", raising=False)
    token, users, channels = discord_bot._discord_settings()
    assert token == "saved-token"
    assert users == {12345}
    assert channels == {67890}


def test_discord_settings_environment_token_overrides_saved_token(monkeypatch):
    from notx import discord_bot
    monkeypatch.setattr(discord_bot, "load_config", lambda: {
        "discord": {"token": "saved-token", "allowed_user_ids": [123], "allowed_channel_ids": []}
    })
    monkeypatch.setenv("NOTX_DISCORD_TOKEN", "environment-token")
    token, users, channels = discord_bot._discord_settings()
    assert token == "environment-token"


def test_discord_settings_rejects_boolean_ids(monkeypatch):
    from notx import discord_bot
    monkeypatch.setattr(discord_bot, "load_config", lambda: {
        "discord": {"token": "saved-token", "allowed_user_ids": [True], "allowed_channel_ids": []}
    })
    monkeypatch.delenv("NOTX_DISCORD_TOKEN", raising=False)
    with pytest.raises(RuntimeError, match="valid positive numeric"):
        discord_bot._discord_settings()


def test_new_emergency_stop_cannot_be_cleared_by_stale_resume(tmp_path, monkeypatch):
    from notx import safety
    monkeypatch.setattr(safety, "CONFIG_DIR", tmp_path)
    monkeypatch.setattr(safety, "STOP_FILE", tmp_path / "STOP")
    first = safety.emergency_stop()
    assert safety.stop_token() == first
    second = safety.emergency_stop()
    assert second != first
    assert not safety.resume(expected_token=first)
    assert safety.is_stopped()
    assert safety.resume(expected_token=second)
    assert not safety.is_stopped()


def test_provider_url_rejects_bare_query_or_fragment_delimiter():
    with pytest.raises(ValueError, match="valid HTTP"):
        validate_provider("custom", "model", "https://example.com/v1?")
    with pytest.raises(ValueError, match="valid HTTP"):
        validate_provider("custom", "model", "https://example.com/v1#")


def test_setup_invalid_provider_does_not_change_existing_settings(tmp_path, monkeypatch):
    from notx import cli
    from notx.config import load_config
    monkeypatch.setattr("notx.config.CONFIG_DIR", tmp_path)
    monkeypatch.setattr("notx.config.CONFIG_FILE", tmp_path / "config.json")
    monkeypatch.setattr(cli, "CONFIG_FILE", tmp_path / "config.json")
    save_config({
        "access": {"mode": "custom", "allowed_tools": ["read_text_file"]},
        "provider": {"name": "openai", "model": "old-model", "base_url": "", "api_key": "old-secret"},
    })
    answers = iter(["full", "y", "y", "not-a-provider", "model", ""])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    assert cli._setup() == 2
    config = load_config()
    assert config["access"]["mode"] == "custom"
    assert config["access"]["allowed_tools"] == ["read_text_file"]
    assert config["provider"]["model"] == "old-model"
    assert config["provider"]["api_key"] == "old-secret"


def test_setup_without_provider_preserves_existing_provider(tmp_path, monkeypatch):
    from notx import cli
    from notx.config import load_config
    monkeypatch.setattr("notx.config.CONFIG_DIR", tmp_path)
    monkeypatch.setattr("notx.config.CONFIG_FILE", tmp_path / "config.json")
    monkeypatch.setattr(cli, "CONFIG_FILE", tmp_path / "config.json")
    save_config({
        "access": {"mode": "custom", "allowed_tools": ["read_text_file"]},
        "provider": {"name": "openai", "model": "keep-me", "base_url": "", "api_key": "secret"},
    })
    answers = iter(["standard", "n"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    assert cli._setup() == 0
    config = load_config()
    assert config["access"]["mode"] == "standard"
    assert config["provider"]["model"] == "keep-me"
    assert config["provider"]["api_key"] == "secret"


def test_cli_display_escapes_terminal_control_sequences():
    from notx.cli import _display_text
    assert _display_text("hello\x1b[2Jworld\x07") == r"hello\x1b[2Jworld\x07"


def test_gateway_body_reader_uses_single_total_deadline(monkeypatch):
    from notx.gateway import _read_request_body
    class Stream:
        def __init__(self):
            self.parts = [b"abc", b"def"]
        def read1(self, size):
            return self.parts.pop(0) if self.parts else b""
    class Connection:
        def __init__(self):
            self.timeouts = []
        def settimeout(self, value):
            self.timeouts.append(value)
    connection = Connection()
    body = _read_request_body(Stream(), connection, 6, 10)
    assert body == b"abcdef"
    assert len(connection.timeouts) == 3


def test_gateway_returns_safe_error_on_local_storage_failure(monkeypatch):
    from notx import gateway
    handler = gateway.Handler.__new__(gateway.Handler)
    handler.path = "/v1/chat/completions"
    handler.headers = {}
    responses = []
    handler.send_json = lambda status, payload: responses.append((status, payload))
    monkeypatch.setattr(gateway, "load_config", lambda: (_ for _ in ()).throw(PermissionError("secret path detail")))
    handler.do_POST()
    assert responses == [(503, {"error": "local_storage_unavailable"})]



def test_custom_access_can_revoke_mobile_permission(monkeypatch):
    from notx import cli
    config = {"access": {"mode": "custom", "allowed_tools": ["mobile", "terminal"]}}
    monkeypatch.setattr(cli, "load_config", lambda: config)
    monkeypatch.setattr(cli, "current_access_mode", lambda: "custom")
    monkeypatch.setattr(cli, "update_config", lambda mutator: mutator(config))
    assert cli.main(["acc", "--revoke-tool", "mobile"]) == 0
    assert config["access"]["allowed_tools"] == ["terminal"]



def test_terminal_runner_enforces_timeout(monkeypatch):
    import sys
    from notx import terminal
    monkeypatch.setattr(terminal, "load_config", lambda: {"access": {"mode": "full"}})
    monkeypatch.setattr(terminal, "is_stopped", lambda: False)
    monkeypatch.setattr(terminal, "require_running", lambda: None)
    result = terminal.run_command(
        [sys.executable, "-c", "import time; time.sleep(2)"],
        confirmed=True,
        timeout=0.1,
    )
    assert result == 124


def test_terminal_rejects_non_finite_or_invalid_timeouts(monkeypatch):
    import sys
    from notx import terminal

    monkeypatch.setattr(terminal, "load_config", lambda: {"access": {"mode": "full"}})
    monkeypatch.setattr(terminal, "require_running", lambda: None)
    command = [sys.executable, "-c", "print('ok')"]
    for timeout in (float("nan"), float("inf"), float("-inf"), True, "5", 0, -1):
        with pytest.raises(ValueError, match="timeout"):
            terminal.run_command(command, confirmed=True, timeout=timeout)
        with pytest.raises(ValueError, match="timeout"):
            terminal.run_command_capture(command, confirmed=True, timeout=timeout)


def test_terminal_capture_requires_positive_integer_output_limit(monkeypatch):
    import sys
    from notx import terminal

    monkeypatch.setattr(terminal, "load_config", lambda: {"access": {"mode": "full"}})
    monkeypatch.setattr(terminal, "require_running", lambda: None)
    command = [sys.executable, "-c", "print('ok')"]
    for limit in (0, -1, True, 1.5, "100"):
        with pytest.raises(ValueError, match="output limit"):
            terminal.run_command_capture(command, confirmed=True, max_output_bytes=limit)


def test_dependency_installer_rejects_invalid_timeouts(monkeypatch):
    from notx import environment

    monkeypatch.setattr(environment, "require_running", lambda: None)
    for timeout in (float("nan"), float("inf"), float("-inf"), True, "60", 0, -1):
        with pytest.raises(ValueError, match="timeout"):
            environment.install_dependency("git", timeout=timeout)



def test_tool_runtime_schemas_are_registered_and_used():
    from notx.tool_runtime import TOOL_SCHEMAS, available_tools
    from notx.tools import get_tool, list_schemas

    registered = list_schemas()
    assert [item["function"]["name"] for item in registered] == [
        item["function"]["name"] for item in TOOL_SCHEMAS
    ]
    for schema in TOOL_SCHEMAS:
        assert get_tool(schema["function"]["name"]) is not None
    standard = available_tools({"access": {"mode": "standard"}})
    assert all(get_tool(item["function"]["name"]) is not None for item in standard)



def test_access_profiles_use_only_registered_provider_schemas():
    from notx.tool_runtime import available_tools
    from notx.tools import get_tool, list_schemas

    registry = list_schemas()
    registry_by_name = {item["function"]["name"]: item for item in registry}
    profiles = [
        {"access": {"mode": "standard"}},
        {"access": {"mode": "custom", "allowed_tools": ["terminal", "mobile", "write_text_file"]}},
        {"access": {"mode": "full"}},
    ]
    for config in profiles:
        for schema in available_tools(config):
            name = schema["function"]["name"]
            assert name in registry_by_name
            assert schema == registry_by_name[name]
            assert get_tool(name) is not None


def test_registry_confirmation_metadata_matches_high_risk_tool_set():
    from notx.tool_runtime import TOOL_SCHEMAS
    from notx.tools import get_tool

    confirmation_required = {
        "run_terminal_command", "write_text_file", "install_dependency",
        "install_github_skill", "android_tap",
        "browser_click", "browser_fill", "browser_type", "browser_press_key",
    }
    for schema in TOOL_SCHEMAS:
        name = schema["function"]["name"]
        tool = get_tool(name)
        assert tool is not None
        assert tool.requires_confirmation is (name in confirmation_required)


def test_managed_process_returns_timeout_and_bounded_output(monkeypatch):
    import sys
    from notx import safety

    monkeypatch.setattr(safety, "is_stopped", lambda: False)
    result = safety.run_managed_process(
        [sys.executable, "-c", "print('x' * 1000)"],
        timeout=5,
        capture_output=True,
        max_output_bytes=32,
    )
    assert result["exit_code"] == 0
    assert result["truncated"] is True
    assert len(result["output"].encode("utf-8")) == 32


def test_managed_process_honors_emergency_stop(monkeypatch):
    import sys
    from notx import safety

    checks = {"count": 0}

    def stop_after_start():
        checks["count"] += 1
        return checks["count"] >= 2

    monkeypatch.setattr(safety, "is_stopped", stop_after_start)
    result = safety.run_managed_process(
        [sys.executable, "-c", "import time; time.sleep(10)"],
        timeout=15,
    )
    assert result["stopped"] is True
    assert result["exit_code"] == 130



def test_custom_setup_collects_and_persists_explicit_tool_grants(tmp_path, monkeypatch):
    from notx import cli
    from notx.config import load_config
    monkeypatch.setattr("notx.config.CONFIG_DIR", tmp_path)
    monkeypatch.setattr("notx.config.CONFIG_FILE", tmp_path / "config.json")
    monkeypatch.setattr(cli, "CONFIG_FILE", tmp_path / "config.json")
    answers = iter(["custom", "read_text_file, terminal", "n"])
    monkeypatch.setattr("builtins.input", lambda *_: next(answers))
    assert cli._setup() == 0
    config = load_config()
    assert config["access"]["mode"] == "custom"
    assert config["access"]["allowed_tools"] == ["read_text_file", "terminal"]


def test_soul_cli_edit_saves_local_override(tmp_path, monkeypatch):
    from notx import cli, soul
    monkeypatch.setattr(soul, "CONFIG_DIR", tmp_path)
    answers = iter(["Identity guidance", "Stay concise", ".", "y"])
    monkeypatch.setattr("builtins.input", lambda *_: next(answers))
    assert cli.main(["soul", "edit"]) == 0
    assert (tmp_path / "SOUL.md").read_text(encoding="utf-8") == "Identity guidance\nStay concise\n"


def test_provider_verification_uses_saved_configuration(monkeypatch):
    from notx import providers

    captured = {}

    def fake_completion(config, messages, timeout):
        captured["config"] = config
        captured["messages"] = messages
        captured["timeout"] = timeout
        return "NotX provider connection verified."

    monkeypatch.setattr(providers, "chat_completion", fake_completion)
    config = {"provider": {"name": "openai", "model": "test-model", "api_key": "fixture"}}
    result = providers.verify_provider(config)
    assert result["status"] == "verified"
    assert result["provider"] == "openai"
    assert captured["config"] == config
    assert captured["timeout"] == 20
    assert captured["messages"][0]["role"] == "user"



@pytest.mark.skipif(__import__("os").name != "nt", reason="Windows process-tree termination only")
def test_windows_managed_stop_terminates_descendant_process(tmp_path, monkeypatch):
    import subprocess
    import sys
    from notx import safety

    marker = tmp_path / "child.pid"
    import csv
    child_code = (
        "import os,pathlib,sys,time; p=pathlib.Path(sys.argv[1]); tmp=p.with_suffix('.tmp'); "
        "tmp.write_text(str(os.getpid())); tmp.replace(p); time.sleep(30)"
    )
    parent_code = (
        "import subprocess,sys,time; subprocess.Popen([sys.executable, '-c', *sys.argv[1:]]); "
        "time.sleep(30)"
    )

    def stopped():
        return marker.exists()

    monkeypatch.setattr(safety, "is_stopped", stopped)
    result = safety.run_managed_process(
        [sys.executable, "-c", parent_code, child_code, str(marker)],
        timeout=15,
    )
    assert result["stopped"] is True
    child_pid = marker.read_text(encoding="utf-8")
    listing = subprocess.run(
        ["tasklist", "/FI", f"PID eq {int(child_pid)}", "/FO", "CSV", "/NH"],
        capture_output=True, text=True, check=True,
    )
    assert all(row[1] != child_pid for row in csv.reader(listing.stdout.splitlines()) if len(row) >= 2)




@pytest.mark.skipif(__import__("os").name != "posix", reason="POSIX process-group behavior only")
def test_managed_stop_kills_descendant_that_ignores_sigterm(tmp_path, monkeypatch):
    import os
    import sys
    import time
    from notx import safety

    pid_file = tmp_path / "child.pid"
    child_code = (
        "import os,pathlib,signal,sys,time; signal.signal(signal.SIGTERM, signal.SIG_IGN); "
        "pathlib.Path(sys.argv[1]).write_text(str(os.getpid())); time.sleep(30)"
    )
    parent_code = (
        "import subprocess,sys,time; subprocess.Popen([sys.executable, '-c', *sys.argv[1:]]); "
        "time.sleep(30)"
    )
    monkeypatch.setattr(safety, "is_stopped", lambda: pid_file.exists())
    result = safety.run_managed_process(
        [sys.executable, "-c", parent_code, child_code, str(pid_file)],
        timeout=15,
    )
    assert result["stopped"] is True
    assert result["exit_code"] == 130
    child_pid = int(pid_file.read_text(encoding="utf-8"))
    deadline = time.monotonic() + 3
    while time.monotonic() < deadline:
        try:
            os.kill(child_pid, 0)
        except ProcessLookupError:
            break
        time.sleep(0.05)
    else:
        pytest.fail("Descendant process survived emergency STOP")


@pytest.mark.skipif(__import__("os").name != "posix", reason="POSIX process-group behavior only")
@pytest.mark.parametrize("interrupt, expected", [("stop", 130), ("timeout", 124)])
def test_terminal_stop_kills_descendant_that_ignores_sigterm(tmp_path, monkeypatch, interrupt, expected):
    import os
    import sys
    import time
    from notx import terminal

    pid_file = tmp_path / "terminal-child.pid"
    child_code = (
        "import os,pathlib,signal,sys,time; signal.signal(signal.SIGTERM, signal.SIG_IGN); "
        "pathlib.Path(sys.argv[1]).write_text(str(os.getpid())); time.sleep(30)"
    )
    parent_code = (
        "import subprocess,sys,time; subprocess.Popen([sys.executable, '-c', *sys.argv[1:]]); "
        "time.sleep(30)"
    )
    monkeypatch.setattr(terminal, "load_config", lambda: {"access": {"mode": "full"}})
    monkeypatch.setattr(terminal, "is_stopped", lambda: interrupt == "stop" and pid_file.exists())
    monkeypatch.setattr(terminal, "require_running", lambda: None)
    assert terminal.run_command(
        [sys.executable, "-c", parent_code, child_code, str(pid_file)],
        confirmed=True,
        timeout=15 if interrupt == "stop" else 1.5,
    ) == expected
    child_pid = int(pid_file.read_text(encoding="utf-8"))
    deadline = time.monotonic() + 3
    while time.monotonic() < deadline:
        try:
            os.kill(child_pid, 0)
        except ProcessLookupError:
            break
        time.sleep(0.05)
    else:
        pytest.fail("Terminal descendant survived emergency STOP")


def test_dependency_installer_propagates_emergency_stop(monkeypatch):
    from notx import environment

    monkeypatch.setattr(environment, "require_running", lambda: None)
    monkeypatch.setattr(environment, "detect_environment", lambda: {
        "package_manager": "termux",
        "available": {"git": False},
    })
    monkeypatch.setattr(environment, "request_approval", lambda *args, **kwargs: True)
    monkeypatch.setattr(environment, "load_config", lambda: {})
    monkeypatch.setattr(environment, "run_managed_process", lambda *args, **kwargs: {
        "stopped": True, "timed_out": False, "exit_code": 130,
    })
    with pytest.raises(RuntimeError, match="emergency STOP"):
        environment.install_dependency("git")


def test_github_skill_download_propagates_emergency_stop(monkeypatch):
    from notx import skills

    monkeypatch.setattr(skills, "require_running", lambda: None)
    monkeypatch.setattr(skills, "run_managed_process", lambda *args, **kwargs: {
        "stopped": True, "timed_out": False, "exit_code": 130,
    })
    with pytest.raises(RuntimeError, match="emergency STOP"):
        skills.install_github_skill(
            "https://github.com/example/example-skill",
            approved=True,
        )


def test_adb_runner_propagates_emergency_stop(monkeypatch):
    from notx import mobile

    monkeypatch.setattr(mobile, "require_running", lambda: None)
    monkeypatch.setattr(mobile, "run_managed_process", lambda *args, **kwargs: {
        "stopped": True, "timed_out": False, "exit_code": 130,
    })
    with pytest.raises(RuntimeError, match="emergency STOP"):
        mobile._run(["adb", "devices"])


def test_chat_response_is_not_returned_if_stop_activates_during_provider_call(monkeypatch):
    from notx import agent

    called = []

    def reply(*args, **kwargs):
        called.append(True)
        return "provider reply"

    def require_running():
        if called:
            raise RuntimeError("NotX is stopped")

    monkeypatch.setattr(agent, "require_running", require_running)
    monkeypatch.setattr(agent, "load_config", lambda: {"memory": {"enabled": False}})
    monkeypatch.setattr(agent, "list_notes", lambda limit: [])
    monkeypatch.setattr(agent, "read_soul", lambda: "")
    monkeypatch.setattr(agent, "chat_completion", reply)

    with pytest.raises(RuntimeError, match="stopped"):
        agent.respond("hello")
    assert called == [True]


def test_objective_text_only_response_is_not_success_after_stop(monkeypatch):
    from notx import agent, tool_runtime

    called = []

    def reply(*args, **kwargs):
        called.append(True)
        return "provider reply"

    def require_running():
        if called:
            raise RuntimeError("NotX is stopped")

    monkeypatch.setattr(agent, "require_running", require_running)
    monkeypatch.setattr(agent, "load_config", lambda: {"memory": {"enabled": False}, "access": {"mode": "standard"}})
    monkeypatch.setattr(agent, "list_notes", lambda limit: [])
    monkeypatch.setattr(agent, "read_soul", lambda: "")
    monkeypatch.setattr(tool_runtime, "available_tools", lambda config: [])
    monkeypatch.setattr(agent, "chat_completion", reply)

    with pytest.raises(RuntimeError, match="stopped"):
        agent.run_objective("hello")
    assert called == [True]


def test_objective_tool_turn_is_not_accepted_after_stop(monkeypatch):
    from notx import agent, providers, tool_runtime

    called = []

    def reply(*args, **kwargs):
        called.append(True)
        return {"content": "completed", "tool_calls": []}

    def require_running():
        if called:
            raise RuntimeError("NotX is stopped")

    monkeypatch.setattr(agent, "require_running", require_running)
    monkeypatch.setattr(agent, "load_config", lambda: {"memory": {"enabled": False}, "access": {"mode": "full"}})
    monkeypatch.setattr(agent, "list_notes", lambda limit: [])
    monkeypatch.setattr(agent, "read_soul", lambda: "")
    monkeypatch.setattr(tool_runtime, "available_tools", lambda config: [{"type": "function", "function": {"name": "read_text_file"}}])
    monkeypatch.setattr(providers, "chat_completion_turn", reply)

    with pytest.raises(RuntimeError, match="stopped"):
        agent.run_objective("hello")
    assert called == [True]


def test_windows_tree_kill_failure_falls_back_to_direct_child(monkeypatch):
    from notx import safety

    class ManagedProcess:
        pid = 12345

        def __init__(self):
            self.terminated = False

        def poll(self):
            return None

        def terminate(self):
            self.terminated = True

        def wait(self, timeout=None):
            return 0

    def failed_taskkill(command, **kwargs):
        assert command == ["taskkill", "/PID", "12345", "/T", "/F"]
        assert kwargs["check"] and kwargs["timeout"] == 3
        raise safety.subprocess.CalledProcessError(1, command)

    process = ManagedProcess()
    monkeypatch.setattr(safety.os, "name", "nt")
    monkeypatch.setattr(safety.subprocess, "run", failed_taskkill)
    safety._terminate_process_tree(process)
    assert process.terminated is True


def test_gateway_rejects_request_when_emergency_stop_is_active(monkeypatch, tmp_path):
    from notx import gateway, safety

    handler = gateway.Handler.__new__(gateway.Handler)
    handler.path = "/v1/chat/completions"
    handler.headers = {
        "Authorization": "Bearer test-token",
        "Content-Length": "44",
    }
    responses = []
    handler.send_json = lambda status, payload: responses.append((status, payload))
    monkeypatch.setattr(gateway, "load_config", lambda: {
        "gateway": {"api_token": "test-token"},
    })
    marker = tmp_path / "STOP"
    marker.touch()
    monkeypatch.setattr(safety, "STOP_FILE", marker)
    monkeypatch.setattr(
        gateway,
        "run_objective",
        lambda *args, **kwargs: pytest.fail("Gateway executed an objective while stopped"),
    )

    handler.do_POST()
    assert responses == [(503, {"error": "NotX is stopped"})]


def test_environment_reports_compatibility_storage_and_optional_components():
    from notx.environment import detect_environment, MIN_FREE_BYTES

    result = detect_environment()
    assert "python_supported" in result
    assert "architecture_supported" in result
    assert result["storage"]["total_bytes"] >= 0
    assert result["storage"]["free_bytes"] >= 0
    assert result["core_minimum_free_bytes"] == MIN_FREE_BYTES
    assert result["optional_components"] == ["adb", "curl", "ffmpeg"]
    assert result["models_downloaded_automatically"] is False


def test_runtime_dependency_verification_uses_version_probe(monkeypatch):
    from notx import environment

    monkeypatch.setattr(environment, "detect_environment", lambda: {
        "executables": {"git": "/usr/bin/git"}
    })
    seen = {}
    def fake_managed_process(command, **kwargs):
        seen["command"] = command
        seen["timeout"] = kwargs["timeout"]
        seen["capture_output"] = kwargs["capture_output"]
        return {
            "exit_code": 0, "output": "git version 2.0",
            "stopped": False, "timed_out": False,
        }
    monkeypatch.setattr(environment, "run_managed_process", fake_managed_process)

    result = environment.verify_dependency("git")
    assert result["verified"] is True
    assert result["version"] == "git version 2.0"
    assert seen["command"] == ["/usr/bin/git", "--version"]
    assert seen["timeout"] == 10
    assert seen["capture_output"] is True


def test_runtime_dependency_verification_rejects_missing_and_unknown_tools(monkeypatch):
    from notx import environment

    monkeypatch.setattr(environment, "detect_environment", lambda: {"executables": {"adb": None}})
    assert environment.verify_dependency("adb")["verified"] is False
    with pytest.raises(ValueError, match="Unsupported dependency"):
        environment.verify_dependency("unknown")


@pytest.mark.parametrize("metadata", [
    {}, {"executables": None}, {"executables": {}}, {"executables": []},
    {"executables": {"git": None}}, {"executables": {"git": ""}},
    {"executables": {"git": 123}}, {"executables": {"git": "git\0bad"}},
])
def test_dependency_verification_does_not_trust_availability_without_path(monkeypatch, metadata):
    from notx import environment

    monkeypatch.setattr(environment, "detect_environment", lambda: {
        "available": {"git": True}, "package_manager": "termux", **metadata
    })

    def unexpected(*args, **kwargs):
        pytest.fail("A missing path must not trigger a probe or package installation.")

    monkeypatch.setattr(environment, "run_managed_process", unexpected)
    assert not environment.verify_dependency("git")["verified"]
    with pytest.raises(RuntimeError, match="failed its version check"):
        environment.install_dependency("git")

@pytest.mark.parametrize("probe_ok,expected_exit", [(True, 0), (False, 1)])
def test_env_verify_exit_code_reflects_dependency_probe(monkeypatch, capsys, probe_ok, expected_exit):
    from notx import cli, environment

    monkeypatch.setattr(environment, "detect_environment", lambda: {
        "available": {"git": True},
        "python_supported": True,
        "architecture_supported": True,
        "storage": {"sufficient_for_core": True},
    })
    monkeypatch.setattr(environment, "verify_dependency", lambda name: {
        "tool": name, "verified": probe_ok,
    })

    assert cli.main(["env", "--verify"]) == expected_exit
    output = json.loads(capsys.readouterr().out)
    assert output["verification"]["git"]["verified"] is probe_ok


@pytest.mark.skipif(__import__("os").name != "nt", reason="Windows job containment")
@pytest.mark.parametrize("interrupt", ["timeout", "stop"])
def test_windows_interrupt_cleans_descendant_after_parent_exit(tmp_path, monkeypatch, interrupt):
    import ctypes
    import sys
    from ctypes import wintypes
    from notx import safety

    pid_file = tmp_path / "child.pid"
    child = "import os,pathlib,sys,time;pathlib.Path(sys.argv[1]).write_text(str(os.getpid()));time.sleep(120)"
    parent = "import subprocess,sys;subprocess.Popen([sys.executable,'-c',*sys.argv[1:]])"
    from contextlib import contextmanager
    leaders = []
    start = safety.managed_child

    @contextmanager
    def capture_leader(*args, **options):
        with start(*args, **options) as process:
            leaders.append(process)
            yield process

    monkeypatch.setattr(safety, "managed_child", capture_leader)
    if interrupt == "stop":
        monkeypatch.setattr(safety, "is_stopped", lambda: bool(
            leaders and pid_file.exists() and leaders[0].poll() is not None))
    result = safety.run_managed_process([sys.executable, "-c", parent, child, str(pid_file)],
                                        timeout=3 if interrupt == "timeout" else 15, capture_output=True)
    assert result["exit_code"] == (124 if interrupt == "timeout" else 130)
    assert result["timed_out" if interrupt == "timeout" else "stopped"]
    assert leaders[0].returncode == 0  # The original leader exited normally.
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenProcess.restype = wintypes.HANDLE
    handle = kernel.OpenProcess(0x00100000, False, int(pid_file.read_text()))
    if handle:
        try:
            assert kernel.WaitForSingleObject(wintypes.HANDLE(handle), 3000) == 0
        finally:
            kernel.CloseHandle(wintypes.HANDLE(handle))
    else:
        assert ctypes.get_last_error() == 87  # No such process.
