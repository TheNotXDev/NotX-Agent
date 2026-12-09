from unittest.mock import MagicMock

from notx import cli, config, gateway


def test_gateway_token_not_printed_or_rotated_on_restart(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(config, "CONFIG_DIR", tmp_path)
    monkeypatch.setattr(config, "CONFIG_FILE", tmp_path / "config.json")
    monkeypatch.setattr(gateway, "BoundedThreadingHTTPServer", MagicMock())
    assert cli.main(["gateway"]) == 0
    token = config.load_config()["gateway"]["api_token"]
    assert len(token) >= 32
    assert cli.main(["gateway"]) == 0
    assert config.load_config()["gateway"]["api_token"] == token
    output = capsys.readouterr()
    assert token not in output.out + output.err


def test_gateway_token_is_shown_only_after_explicit_operator_request(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(config, "CONFIG_DIR", tmp_path)
    monkeypatch.setattr(config, "CONFIG_FILE", tmp_path / "config.json")
    monkeypatch.setattr(gateway, "BoundedThreadingHTTPServer", MagicMock())

    assert cli.main(["gateway"]) == 0
    token = config.load_config()["gateway"]["api_token"]
    output = capsys.readouterr()
    assert token not in output.out + output.err

    assert cli.main(["gateway", "--show-token"]) == 0
    output = capsys.readouterr()
    assert token in output.out
    assert "only because --show-token was requested" in output.out


def test_gateway_token_rotation_validates_before_save_without_starting_server(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(config, "CONFIG_DIR", tmp_path)
    monkeypatch.setattr(config, "CONFIG_FILE", tmp_path / "config.json")
    server = MagicMock()
    monkeypatch.setattr(gateway, "BoundedThreadingHTTPServer", server)
    token = "synthetic-operator-token-for-testing-only"
    monkeypatch.setattr(cli, "_hidden_secret", lambda prompt: token)
    assert cli.main(["gateway", "--configure-token"]) == 0
    assert config.load_config()["gateway"]["api_token"] == token
    monkeypatch.setattr(cli, "_hidden_secret", lambda prompt: "too-short")
    assert cli.main(["gateway", "--configure-token"]) != 0
    assert config.load_config()["gateway"]["api_token"] == token
    server.assert_not_called()
    output = capsys.readouterr()
    assert token not in output.out + output.err


def test_gateway_journal_records_steps_without_prompt_or_reply(tmp_path, monkeypatch):
    from notx import conversations
    from notx.execution_journal import current_journal
    original = conversations._database
    monkeypatch.setattr(conversations, "_database", lambda *args: original(tmp_path / "history.sqlite"))
    def objective(text, history):
        journal = current_journal()
        step, = journal.plan_round(["list_directory"])
        journal.finish_step(step, "list_directory", "completed")
        return "private reply"
    monkeypatch.setattr(gateway, "run_objective", objective)
    ids = []
    assert gateway._journaled_objective("private prompt", [], ids.append) == "private reply"
    record = conversations.get_conversation(ids[0])
    assert [r["content"] for r in record["messages"]] == ["Gateway objective accepted", "completed"]
    assert conversations.list_tool_steps(ids[0])[0]["status"] == "completed"
    assert not conversations.search_conversations("private")


def test_gateway_journal_fails_closed_before_provider_and_records_interruption(tmp_path, monkeypatch):
    import sqlite3
    import pytest
    from notx import safety, conversations
    orig = conversations._database
    monkeypatch.setattr(conversations, "_database", lambda *args: orig(tmp_path / "state.sqlite"))
    ids = []
    def interrupted(*args):
        raise safety.EmergencyStop("stopped")
    monkeypatch.setattr(gateway, "run_objective", interrupted)
    with pytest.raises(safety.EmergencyStop):
        gateway._journaled_objective("secret", [], ids.append)
    assert conversations.get_conversation(ids[0])["messages"][-1]["content"] == "interrupted"
    def unavailable():
        raise sqlite3.OperationalError("private storage detail")
    monkeypatch.setattr(conversations, "_database", unavailable)
    monkeypatch.setattr(gateway, "run_objective", lambda *a: pytest.fail("provider called before durable record"))
    with pytest.raises(sqlite3.Error):
        gateway._journaled_objective("secret", [], ids.append)


def test_ipv6_gateway_announces_usable_url(tmp_path, monkeypatch, capsys):
    from urllib.parse import urlsplit

    monkeypatch.setattr(config, "CONFIG_DIR", tmp_path)
    monkeypatch.setattr(config, "CONFIG_FILE", tmp_path / "config.json")
    monkeypatch.setattr(gateway, "IPv6ThreadingHTTPServer", MagicMock())
    gateway.serve("::1", 8877)
    url = urlsplit(capsys.readouterr().out.splitlines()[0].removeprefix("NotX API: "))
    assert (url.scheme, url.hostname, url.port) == ("http", "::1", 8877)


def test_token_rotation_rejects_malformed_gateway_without_modifying_state(tmp_path, monkeypatch, capsys):
    path = tmp_path / "config.json"
    path.write_text('{"gateway":null}')
    monkeypatch.setattr(config, "CONFIG_FILE", path)
    token = "synthetic-gateway-test-token-more-than-32"
    monkeypatch.setattr(cli, "_hidden_secret", lambda _: token)
    assert cli.main(["gateway", "--configure-token"]) == 2
    output = capsys.readouterr()
    assert "Gateway configuration" in output.err
    assert token not in output.err + output.out
    assert path.read_text() == '{"gateway":null}'
