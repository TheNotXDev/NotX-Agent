from pathlib import Path

from notx import agent
from notx import conversations
from notx.cli import _chat, _parser


def test_chat_persists_messages_and_reopens_existing_conversation(tmp_path: Path, monkeypatch):
    database = tmp_path / "conversations.sqlite3"
    monkeypatch.setattr(conversations, "DB_PATH", database)
    prompts = iter(["hello NotX", "/exit"])
    monkeypatch.setattr("builtins.input", lambda _prompt: next(prompts))
    monkeypatch.setattr(agent, "run_objective", lambda text, history: "hello operator")

    assert _chat(project_id="notx-project") == 0
    saved = conversations.list_conversations("notx-project")
    assert len(saved) == 1
    conversation_id = saved[0]["id"]
    messages = conversations.get_conversation(conversation_id)["messages"]
    assert [(item["role"], item["content"]) for item in messages] == [
        ("user", "hello NotX"),
        ("assistant", "hello operator"),
    ]

    captured = {}
    prompts = iter(["continue this chat", "/exit"])
    monkeypatch.setattr("builtins.input", lambda _prompt: next(prompts))

    def inspect_history(text, history):
        captured["text"] = text
        captured["history"] = history
        return "unused"

    monkeypatch.setattr(agent, "run_objective", inspect_history)
    assert _chat(conversation_id=conversation_id) == 0
    assert captured == {
        "text": "continue this chat",
        "history": [
            {"role": "user", "content": "hello NotX"},
            {"role": "assistant", "content": "hello operator"},
        ],
    }


def test_clear_starts_new_conversation_without_deleting_previous(tmp_path: Path, monkeypatch):
    database = tmp_path / "conversations.sqlite3"
    monkeypatch.setattr(conversations, "DB_PATH", database)
    prompts = iter(["first message", "/clear", "second message", "/exit"])
    monkeypatch.setattr("builtins.input", lambda _prompt: next(prompts))
    monkeypatch.setattr(agent, "run_objective", lambda text, history: f"reply to {text}")

    assert _chat(project_id="project-a") == 0
    saved = conversations.list_conversations("project-a")
    assert len(saved) == 2
    saved_by_messages = {
        tuple(item["content"] for item in conversations.get_conversation(row["id"])["messages"])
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
