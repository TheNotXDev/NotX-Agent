"""V1 workflow regressions for onboarding, scope and durable outcomes."""
import json
import sqlite3
import sys

import pytest

from notx import agent, cli, config, conversations, providers, safety, tool_runtime
from notx.execution_journal import record_execution


@pytest.fixture
def state(tmp_path, monkeypatch):
    original = conversations._database
    monkeypatch.setattr(conversations, "_database", lambda _path=None: original(tmp_path / "state.sqlite3"))
    monkeypatch.setattr(safety, "STOP_FILE", tmp_path / "STOP")
    monkeypatch.setattr(config, "CONFIG_DIR", tmp_path / "private")
    monkeypatch.setattr(config, "CONFIG_FILE", tmp_path / "private" / "config.json")
    return tmp_path


def test_setup_numbered_selection_and_cancel_leave_valid_settings(state, monkeypatch, capsys):
    answers = iter(("1", "y", "local", "demo", "http://127.0.0.1:8080/v1"))
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    monkeypatch.setattr(cli, "_hidden_secret", lambda _: pytest.fail("local setup should not request a secret"))
    assert cli.main(["setup", "--line"]) == 0
    settings = config.load_config()
    assert settings["provider"]["model"] == "demo"
    assert "Package manager:" in capsys.readouterr().out
    monkeypatch.setattr("builtins.input", lambda _: "escape")
    assert cli.main(["setup", "--line"]) == 1
    assert config.load_config() == settings


def test_messaging_has_no_registered_cli_route():
    parser = cli._parser()
    help_text = parser.format_help()
    assert all(name not in help_text for name in ("discord", "telegram", "voice"))
    for retired in ("discord", "telegram"):
        with pytest.raises(SystemExit) as exc:
            parser.parse_args([retired])
        assert exc.value.code == 2


def _turn(name="list_directory", args=None):
    return {"tool_calls": [{"id": "one", "name": name, "arguments": args or {}}]}


def test_one_shot_checks_operator_condition_before_saving_success(state, monkeypatch, capsys):
    import hashlib
    monkeypatch.chdir(state)
    monkeypatch.setattr(providers, "chat_completion_turn", lambda *a: {"content": "I completed the task."})
    digest = hashlib.sha256(b"verified\n").hexdigest()
    args = ["run", "--objective", "Check the receipt", "--expect-text", "receipt.txt", digest]
    (state / "receipt.txt").write_bytes(b"wrong")
    assert cli.main(args) != 0
    captured = capsys.readouterr()
    assert "I completed" not in captured.out and "did not match" in captured.err
    (state / "receipt.txt").write_bytes(b"verified\r\n")
    assert cli.main(args) == 0
    assert "Verified text condition" in capsys.readouterr().out


def test_one_shot_verification_cannot_override_suggest(state, monkeypatch):
    config.update_config(lambda c: c["approval"].update(policy="suggest"))
    monkeypatch.setattr(providers, "chat_completion_turn", lambda *a: pytest.fail("provider charged"))
    monkeypatch.setattr(agent, "chat_completion", lambda *a: pytest.fail("provider charged"))
    assert cli.main(["run", "--objective", "Check", "--expect-text", "a", "0"*64]) != 0


def test_final_text_check_reserves_a_tool_call(state, monkeypatch):
    monkeypatch.setattr(agent, "MAX_TOOL_CALLS", 1)
    monkeypatch.setattr(providers, "chat_completion_turn", lambda *a: _turn())
    monkeypatch.setattr(tool_runtime, "execute_tool", lambda *a: pytest.fail("exceeded budget"))
    with pytest.raises(RuntimeError, match="tool-call limit"):
        agent.run_objective("check", expect_text=["receipt.txt", "0"*64])


def test_failed_assistant_persistence_does_not_print_success(state, monkeypatch, capsys):
    save = conversations.append_message
    def append(cid, role, text):
        if role == "assistant":
            raise sqlite3.OperationalError("disk full")
        return save(cid, role, text)
    monkeypatch.setattr(conversations, "append_message", append)
    monkeypatch.setattr(providers, "chat_completion_turn", lambda *a: {"content": "uncommitted answer"})
    assert cli.main(["run", "--objective", "Say hello"]) != 0
    assert "uncommitted answer" not in capsys.readouterr().out


def test_tool_step_is_persisted_before_dispatch_and_cascade_deleted(state, monkeypatch):
    cid = conversations.create_conversation(project_id="sample")
    mid = conversations.append_message(cid, "user", "Inspect the directory")["id"]
    turns = iter((_turn(args={"path": "private-argument"}), {"content": "done"}))
    monkeypatch.setattr(providers, "chat_completion_turn", lambda *args: next(turns))

    def inspect_step(name, arguments):
        row, = conversations.list_tool_steps(cid)
        assert (row["tool"], row["message_id"], row["status"]) == (name, mid, "pending")
        return "private-output"

    monkeypatch.setattr(tool_runtime, "execute_tool", inspect_step)
    with record_execution(cid, mid) as journal:
        assert agent.run_objective("Inspect the directory") == "done"
    assert journal.summary() == "  list_directory: completed"
    saved = json.dumps(conversations.list_tool_steps(cid))
    assert "private-argument" not in saved and "private-output" not in saved
    assert conversations.delete_conversation(cid)
    assert conversations.list_tool_steps(cid) == []
    assert conversations.search_conversations("Inspect the directory") == []


def test_cannot_dispatch_when_step_cannot_be_saved(state, monkeypatch):
    cid = conversations.create_conversation()
    monkeypatch.setattr(providers, "chat_completion_turn", lambda *args: _turn())
    monkeypatch.setattr(tool_runtime, "execute_tool", lambda *a: pytest.fail("executed without durable step"))
    with record_execution(cid, -1):
        with pytest.raises(RuntimeError, match="message could not be found"):
            agent.run_objective("list files")


def test_interrupted_step_not_recorded_as_success(state, monkeypatch):
    cid = conversations.create_conversation()
    mid = conversations.append_message(cid, "user", "Inspect")["id"]
    monkeypatch.setattr(providers, "chat_completion_turn", lambda *args: _turn())
    def stop(*a):
        safety.emergency_stop()
        return "incorrect success"
    monkeypatch.setattr(tool_runtime, "execute_tool", stop)
    with record_execution(cid, mid):
        with pytest.raises(safety.EmergencyStop):
            agent.run_objective("list")
    assert [r["status"] for r in conversations.list_tool_steps(cid)] == ["interrupted"]


def test_nonzero_process_can_recover_without_claiming_success(state, monkeypatch):
    config.update_config(lambda current: current["access"].update(mode="full"))
    monkeypatch.setattr(tool_runtime, "request_approval", lambda *a, **k: True)
    monkeypatch.chdir(state)
    cid = conversations.create_conversation()
    mid = conversations.append_message(cid, "user", "Try the harmless check")["id"]
    calls = iter((
        _turn("run_terminal_command", {"command": [sys.executable, "-c", "raise SystemExit(7)"]}),
        _turn("read_text_file", {"path": "marker.txt"}),
        {"content": "Read the fallback file after the check failed."},
    ))
    (state / "marker.txt").write_text("safe", encoding="utf-8")
    def turn(config, messages, tools):
        if messages[-1]["role"] == "tool":
            last_tool.append(messages[-1]["content"])
        return next(calls)
    last_tool = []
    monkeypatch.setattr(providers, "chat_completion_turn", turn)
    with record_execution(cid, mid):
        assert "failed" in agent.run_objective("Try the harmless check")
    assert "exit code 7" in last_tool[0] and last_tool[1] == "safe"
    assert [r["status"] for r in conversations.list_tool_steps(cid)] == ["failed", "completed"]


def test_host_install_requires_high_risk_confirmation_even_in_legacy_auto_mode(state, monkeypatch):
    from notx import environment
    config.update_config(lambda c: c["approval"].update(mode="always_approval"))
    monkeypatch.setattr(environment, "detect_environment", lambda: {
        "package_manager": "termux", "available": {"git": False},
    })
    monkeypatch.setattr(environment, "run_managed_process", lambda *a, **kw: pytest.fail("install was not approved"))
    prompts = []
    def ask(action, risk, **kw):
        from notx.approvals import request_approval
        return request_approval(action, risk, config=kw["config"],
                                ask=lambda prompt: prompts.append(prompt) or "Cancel")
    monkeypatch.setattr(environment, "request_approval", ask)
    assert environment.install_dependency("git")["cancelled"]
    assert len(prompts) == 1 and "Type Approve" in prompts[0] and "pkg install" in prompts[0]


def test_start_step_rejects_message_from_other_conversation(state):
    first, second = conversations.create_conversation(), conversations.create_conversation()
    mid = conversations.append_message(first, "user", "hello")["id"]
    with pytest.raises(RuntimeError):
        conversations.start_tool_step(second, mid, "list_directory")
    with sqlite3.connect(state / "state.sqlite3") as db:
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []


def test_verified_restore_preserves_attachments_and_does_not_overwrite(tmp_path):
    original = tmp_path / "original.db"
    restored = tmp_path / "new-state" / "conversations.sqlite3"
    cid = conversations.create_conversation(project_id="red", db_path=original)
    conversations.append_message(cid, "user", "match me", db_path=original)
    attachment = conversations.add_attachment(cid, "sample", b"saved bytes", db_path=original)
    backup = conversations.backup_conversations(tmp_path / "backup", db_path=original)
    assert conversations.restore_conversations(backup, db_path=restored) == restored
    assert conversations.get_conversation(cid, db_path=restored)["project_id"] == "red"
    assert conversations.read_attachment(cid, attachment, db_path=restored) == b"saved bytes"
    with pytest.raises(ValueError, match="existing data was not changed"):
        conversations.restore_conversations(backup, db_path=restored)
    assert conversations.search_conversations("match me", db_path=restored)[0]["id"] == cid
    other = tmp_path / "other.db"
    with sqlite3.connect(other) as conn:
        conn.execute("CREATE TABLE sample (id INT)")
    target = tmp_path / "no-data" / "conversations.sqlite3"
    with pytest.raises(ValueError, match="not a NotX conversation backup"):
        conversations.restore_conversations(other, db_path=target)
    assert not target.exists()


def test_restore_rejects_unexpected_trigger_before_publication(tmp_path):
    original = tmp_path / "original.db"
    conversations.create_conversation(db_path=original)
    with sqlite3.connect(original) as db:
        db.execute("CREATE TRIGGER unexpected AFTER DELETE ON conversations BEGIN SELECT 1; END;")
    target = tmp_path / "new-state" / "conversations.sqlite3"
    with pytest.raises(ValueError, match="unsupported executable schema"):
        conversations.restore_conversations(original, db_path=target)
    assert not target.exists()


def test_entire_round_is_saved_before_first_action_and_verified(state, monkeypatch):
    cid = conversations.create_conversation()
    mid = conversations.append_message(cid, "user", "Inspect")["id"]
    turns = iter(({"tool_calls": [_turn()["tool_calls"][0],
                                 _turn("read_text_file", {"path": "sample"})["tool_calls"][0]]},
                  {"content": "done"}))
    monkeypatch.setattr(providers, "chat_completion_turn", lambda *args: next(turns))
    def tool(name, args):
        if name == "list_directory":
            assert conversations.verified_step_outcomes(cid, mid) == [
                ("list_directory", "pending"), ("read_text_file", "pending")]
        return "sample"
    monkeypatch.setattr(tool_runtime, "execute_tool", tool)
    with record_execution(cid, mid) as journal:
        assert agent.run_objective("Inspect") == "done"
        journal.outcomes.pop()
        with pytest.raises(RuntimeError, match="unverified"):
            journal.verify()


def test_local_recovery_only_offers_operator_named_alternative(state, monkeypatch):
    config.update_config(lambda c: c.update(provider={"name": "local", "model": "fixture"}))
    monkeypatch.chdir(state)
    (state / "fallback.txt").write_text("real content")
    calls = iter((_turn("read_text_file", {"path": "missing.txt"}), {"content": "I will try again."},
                  _turn("read_text_file", {"path": "fallback.txt"}), {"content": "real content"}))
    def reply(config, messages, tools):
        if messages[-1]["role"] == "user" and "Original request:" in messages[-1]["content"]:
            schema, = tools
            assert schema["function"]["parameters"]["properties"]["path"]["enum"] == ["fallback.txt"]
        return next(calls)
    monkeypatch.setattr(providers, "chat_completion_turn", reply)
    assert agent.run_objective("Read missing.txt then fallback.txt") == (
        "Earlier read failed. Verified read of fallback.txt: real content")


def test_cleanup_suggests_only_inactive_conversations_under_pressure(tmp_path, monkeypatch):
    from types import SimpleNamespace
    import shutil

    db = tmp_path / "history"
    first, active = [conversations.create_conversation(db_path=db) for _ in range(2)]
    with sqlite3.connect(db) as conn:
        conn.execute("UPDATE conversations SET updated_at='2000-01-01'")
    conversations.add_attachment(active, "new", b"bytes", db_path=db)
    monkeypatch.setattr(shutil, "disk_usage", lambda _: SimpleNamespace(free=2**40))
    assert not conversations.cleanup_candidates(db_path=db)
    monkeypatch.setattr(shutil, "disk_usage", lambda _: SimpleNamespace(free=1))
    assert [row["id"] for row in conversations.cleanup_candidates(db_path=db)] == [first]
    assert conversations.get_conversation(first, db_path=db)["id"] == first

@pytest.mark.parametrize("count,reason", [(1, "could not verify"), (2, "one alternative")])
def test_failed_read_correction_cannot_start_another_round(state, monkeypatch, count, reason):
    config.update_config(lambda c: c.update(provider={"name": "local", "model": "fixture"}))
    monkeypatch.chdir(state)
    correction = _turn("read_text_file", {"path": "fallback.txt"})
    correction["tool_calls"] *= count
    turns = iter((_turn("read_text_file", {"path": "missing.txt"}), {"content": "Retry"}, correction))
    monkeypatch.setattr(providers, "chat_completion_turn", lambda *args: next(turns))
    with pytest.raises(RuntimeError, match=reason):
        agent.run_objective("Read missing.txt then fallback.txt")
