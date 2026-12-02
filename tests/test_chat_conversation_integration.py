from copy import deepcopy
from pathlib import Path

import pytest

from notx import agent, conversations
from notx.cli import _chat, _parser


def _use_test_database(monkeypatch, database: Path):
    for name in ("create_conversation", "get_conversation", "append_message"):
        original = getattr(conversations, name)

        def bound(*args, _original=original, **kwargs):
            kwargs["db_path"] = database
            return _original(*args, **kwargs)

        monkeypatch.setattr(conversations, name, bound)


def test_chat_persists_messages_and_reopens_existing_conversation(tmp_path: Path, monkeypatch):
    database = tmp_path / "conversations.sqlite3"
    _use_test_database(monkeypatch, database)
    prompts = iter(["hello NotX", "/exit"])
    monkeypatch.setattr("builtins.input", lambda _prompt: next(prompts))
    monkeypatch.setattr(agent, "run_objective", lambda text, history: "hello operator")

    assert _chat(project_id="notx-project") == 0
    saved = conversations.list_conversations("notx-project", db_path=database)
    assert len(saved) == 1
    conversation_id = saved[0]["id"]
    messages = conversations.get_conversation(conversation_id, db_path=database)["messages"]
    assert [(item["role"], item["content"]) for item in messages] == [
        ("user", "hello NotX"),
        ("assistant", "hello operator"),
    ]

    captured = {}
    prompts = iter(["continue this chat", "/exit"])
    monkeypatch.setattr("builtins.input", lambda _prompt: next(prompts))

    def inspect_history(text, history):
        captured["text"] = text
        captured["history"] = deepcopy(history)
        return "continued reply"

    monkeypatch.setattr(agent, "run_objective", inspect_history)
    assert _chat(conversation_id=conversation_id) == 0
    assert captured == {
        "text": "continue this chat",
        "history": [
            {"role": "user", "content": "hello NotX"},
            {"role": "assistant", "content": "hello operator"},
        ],
    }

    saved = conversations.list_conversations("notx-project", db_path=database)
    assert [row["id"] for row in saved] == [conversation_id]
    messages = conversations.get_conversation(conversation_id, db_path=database)["messages"]
    assert [(item["role"], item["content"]) for item in messages] == [
        ("user", "hello NotX"),
        ("assistant", "hello operator"),
        ("user", "continue this chat"),
        ("assistant", "continued reply"),
    ]


def test_chat_keeps_project_and_conversation_history_separate(tmp_path, monkeypatch):
    database = tmp_path / "conversations.sqlite3"
    _use_test_database(monkeypatch, database)
    a = conversations.create_conversation(project_id="one")
    sibling = conversations.create_conversation(project_id="one")
    b = conversations.create_conversation(project_id="two")
    for identifier, content in [(a, "one"), (sibling, "sibling"), (b, "two")]:
        conversations.append_message(identifier, "user", content)

    def capture(text, history):
        assert text == "continue"
        assert history == [{"role": "user", "content": "two"}]
        return "reply for two"

    monkeypatch.setattr(agent, "run_objective", capture)
    prompts = iter(["continue", "/exit"])
    monkeypatch.setattr("builtins.input", lambda _: next(prompts))
    with pytest.raises(ValueError, match="different project"):
        _chat(conversation_id=b, project_id="one")
    assert _chat(conversation_id=b, project_id="two") == 0
    for identifier, expected in [
        (a, ["one"]), (sibling, ["sibling"]), (b, ["two", "continue", "reply for two"])
    ]:
        assert [m["content"] for m in conversations.get_conversation(identifier)["messages"]] == expected


def test_clear_starts_new_conversation_without_deleting_previous(tmp_path: Path, monkeypatch):
    database = tmp_path / "conversations.sqlite3"
    _use_test_database(monkeypatch, database)
    prompts = iter(["first message", "/clear", "second message", "/exit"])
    monkeypatch.setattr("builtins.input", lambda _prompt: next(prompts))
    monkeypatch.setattr(agent, "run_objective", lambda text, history: f"reply to {text}")

    assert _chat(project_id="project-a") == 0
    saved = conversations.list_conversations("project-a", db_path=database)
    assert len(saved) == 2
    saved_by_messages = {
        tuple(item["content"] for item in conversations.get_conversation(row["id"], db_path=database)["messages"])
        for row in saved
    }
    assert saved_by_messages == {
        ("first message", "reply to first message"),
        ("second message", "reply to second message"),
    }


def test_run_command_accepts_conversation_and_project_options():
    args = _parser().parse_args(["run", "--conversation", "conversation-123", "--project", "project-a"])
    assert args.command == "run"
    assert args.conversation == "conversation-123"
    assert args.project == "project-a"
