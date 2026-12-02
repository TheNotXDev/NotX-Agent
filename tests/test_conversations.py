import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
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


def test_initialization_failure_rolls_back_and_can_retry(tmp_path, monkeypatch):
    from notx import conversations

    path = tmp_path / "history.sqlite3"
    connect = conversations._connect

    def fail_during_schema_creation(path):
        db = connect(path)
        db.set_authorizer(lambda action, name, *_:
                          sqlite3.SQLITE_DENY if action == sqlite3.SQLITE_CREATE_TABLE and name == "messages"
                          else sqlite3.SQLITE_OK)
        return db

    with monkeypatch.context() as patch:
        patch.setattr(conversations, "_connect", fail_during_schema_creation)
        with pytest.raises(sqlite3.DatabaseError, match="not authorized"):
            create_conversation(db_path=path)

    identifier = create_conversation(db_path=path)
    append_message(identifier, "user", "recovered", db_path=path)
    assert storage_status(db_path=path)["integrity"] == "ok"
    assert get_conversation(identifier, db_path=path)["messages"][0]["content"] == "recovered"


def test_concurrent_processes_initialize_and_write_one_database(tmp_path):
    path = tmp_path / "history.sqlite3"
    worker = """
import sys
from pathlib import Path
from notx.conversations import append_message, create_conversation
path = Path(sys.argv[1])
marker = sys.argv[2]
key = create_conversation(project_id=marker, db_path=path)
append_message(key, "user", marker, db_path=path)
"""

    def write(index):
        subprocess.run([sys.executable, "-c", worker, str(path), str(index)],
                       timeout=25, check=True, capture_output=True)

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(write, range(8)))
    assert storage_status(db_path=path) == {
        "path": str(path), "exists": True, "size_bytes": path.stat().st_size,
        "integrity": "ok", "conversations": 8, "messages": 8,
    }
    for row in list_conversations(db_path=path):
        messages = get_conversation(row["id"], db_path=path)["messages"]
        assert [message["content"] for message in messages] == [row["project_id"]]


def test_backup_rejects_source_database_as_destination(tmp_path):
    path = tmp_path / "history.sqlite3"
    identifier = create_conversation(db_path=path)
    with pytest.raises(ValueError, match="different file"):
        backup_conversations(path, db_path=path)
    assert get_conversation(identifier, db_path=path)["id"] == identifier


@pytest.mark.parametrize("query", [r"C:\work", r"\%"])
def test_search_treats_backslash_and_wildcards_as_literals(tmp_path, query):
    path = tmp_path / "history.sqlite3"
    identifier = create_conversation(db_path=path)
    append_message(identifier, "user", f"Find {query} inside this message", db_path=path)
    assert [row["id"] for row in search_conversations(query, db_path=path)] == [identifier]


from notx import conversations
import os

def test_attachment_migration_index_recovery_backup_and_cascade(tmp_path):
    db = tmp_path / "history"
    one = conversations.create_conversation("first", "A", db_path=db)
    two = conversations.create_conversation("second", "B", db_path=db)
    conversations.append_message(one, "user", "existing", db_path=db)
    # Restore the exact prior schema layout with existing messages.
    with sqlite3.connect(db) as conn:
        conn.execute("DROP TABLE tool_steps")
        conn.execute("DROP TABLE attachments")
        conn.execute("UPDATE schema_meta SET version=1")
    data = bytes(range(256))
    attachment = conversations.add_attachment(one, "sample.bin", data, db_path=db)
    assert conversations.get_conversation(one, db_path=db)["messages"][0]["content"] == "existing"
    assert conversations.list_attachments(one, db_path=db) == [{"id": attachment, "name": "sample.bin", "size_bytes": 256}]
    assert conversations.list_attachments(two, db_path=db) == []
    with pytest.raises(ValueError, match="not found"):
        conversations.read_attachment(two, attachment, db_path=db)
    backup = conversations.backup_conversations(tmp_path / "copy", db_path=db)
    assert conversations.delete_conversation(one, db_path=db)
    assert not conversations.list_attachments(one, db_path=db)
    assert conversations.read_attachment(one, attachment, db_path=backup) == data
    if os.name == "posix":
        assert db.stat().st_mode & 0o077 == backup.stat().st_mode & 0o077 == 0
    with sqlite3.connect(db) as conn:
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
        assert not conn.execute("SELECT 1 FROM attachments").fetchall()
    with pytest.raises(ValueError):
        conversations.add_attachment(two, "../escape", data, db_path=db)
    with pytest.raises(ValueError):
        conversations.add_attachment(two, "huge", b"x" * (conversations.MAX_ATTACHMENT_BYTES+1), db_path=db)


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

