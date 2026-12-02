from pathlib import Path

import pytest

from notx.conversations import (
    append_message,
    backup_conversations,
    create_conversation,
    delete_conversation,
    get_conversation,
    get_project_context,
    get_user_preferences,
    list_conversations,
    search_conversations,
    set_project_context,
    set_user_preference,
    storage_status,
)


def test_persist_reopen_append_and_search(tmp_path: Path):
    db = tmp_path / "history.sqlite3"
    conversation_id = create_conversation("Build NotX", "project-a", db_path=db)
    append_message(conversation_id, "user", "Implement durable history", db_path=db)
    append_message(conversation_id, "assistant", "I will persist this locally.", db_path=db)

    reopened = get_conversation(conversation_id, db_path=db)
    assert reopened["project_id"] == "project-a"
    assert [m["role"] for m in reopened["messages"]] == ["user", "assistant"]
    assert reopened["messages"][0]["content"] == "Implement durable history"
    assert search_conversations("durable", db_path=db)[0]["id"] == conversation_id


def test_project_scoping_and_separate_profile_context(tmp_path: Path):
    db = tmp_path / "history.sqlite3"
    a = create_conversation("A", "project-a", db_path=db)
    b = create_conversation("B", "project-b", db_path=db)
    append_message(a, "user", "alpha secret phrase", db_path=db)
    append_message(b, "user", "beta phrase", db_path=db)

    assert [c["id"] for c in search_conversations("phrase", "project-a", db_path=db)] == [a]
    set_user_preference("tone", "concise", db_path=db)
    set_project_context("project-a", "branch", "feature/a", db_path=db)
    set_project_context("project-b", "branch", "feature/b", db_path=db)
    assert get_user_preferences(db_path=db)["tone"] == "concise"
    assert get_project_context("project-a", db_path=db)["branch"] == "feature/a"
    assert get_project_context("project-b", db_path=db)["branch"] == "feature/b"


def test_explicit_delete_cascades_messages_and_no_automatic_deletion(tmp_path: Path):
    db = tmp_path / "history.sqlite3"
    old = create_conversation("Keep forever", db_path=db)
    append_message(old, "user", "retained until explicit delete", db_path=db)
    for _ in range(4):
        create_conversation("Another conversation", db_path=db)

    assert len(list_conversations(db_path=db)) == 5
    assert delete_conversation(old, db_path=db) is True
    assert delete_conversation(old, db_path=db) is False
    with pytest.raises(ValueError, match="not found"):
        get_conversation(old, db_path=db)
    assert storage_status(db_path=db)["integrity"] == "ok"


def test_validation_and_backup(tmp_path: Path):
    db = tmp_path / "history.sqlite3"
    with pytest.raises(ValueError):
        create_conversation("", db_path=db)
    conversation_id = create_conversation(db_path=db)
    with pytest.raises(ValueError):
        append_message(conversation_id, "tool", "not an allowed role", db_path=db)
    append_message(conversation_id, "assistant", "backup me", db_path=db)

    backup = backup_conversations(tmp_path / "backup.sqlite3", db_path=db)
    assert backup.exists()
    assert get_conversation(conversation_id, db_path=backup)["messages"][0]["content"] == "backup me"
