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
        result = subprocess.run(
            [sys.executable, "-c", worker, str(path), str(index)],
            timeout=25, check=False, capture_output=True, text=True,
        )
        assert result.returncode == 0, (
            f"worker {index} failed with {result.returncode}: "
            f"stdout={result.stdout!r} stderr={result.stderr!r}"
        )

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(write, range(8)))
    status = storage_status(db_path=path)
    assert status["path"] == str(path)
    assert status["exists"] is True
    assert status["size_bytes"] == path.stat().st_size
    assert status["integrity"] == "ok"
    assert status["conversations"] == 8
    assert status["messages"] == 8
    assert status["attachments"] == 0
    assert status["tool_steps"] == 0
    assert status["free_bytes"] is None or status["free_bytes"] > 0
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


@pytest.mark.parametrize("suffix", ["-wal", "-shm", "-journal"])
def test_restore_preserves_incomplete_destination(tmp_path, suffix):
    from notx.conversations import restore_conversations

    backup = tmp_path / "source"
    create_conversation("source", db_path=backup)
    destination = tmp_path / "restored"
    sidecar = tmp_path / ("restored" + suffix)
    sidecar.write_bytes(b"interrupted database")
    with pytest.raises(ValueError, match="empty"):
        restore_conversations(backup, db_path=destination)
    assert not destination.exists()
    assert sidecar.read_bytes() == b"interrupted database"


def test_restore_requires_attachment_deletion_contract(tmp_path):
    from notx.conversations import restore_conversations

    backup = tmp_path / "source"
    create_conversation("source", db_path=backup)
    with sqlite3.connect(backup) as db:
        db.execute("DROP TABLE attachments")
        db.execute("CREATE TABLE attachments(id INTEGER PRIMARY KEY, conversation_id TEXT, name TEXT, data BLOB)")
    destination = tmp_path / "restored"
    with pytest.raises(ValueError, match="schema"):
        restore_conversations(backup, db_path=destination)
    assert not destination.exists()

def test_storage_status_and_delete_cascade_cover_attachments_and_tool_steps(tmp_path):
    from notx import conversations

    db = tmp_path / "history.sqlite3"
    conversation_id = create_conversation("Storage metrics", db_path=db)
    message = append_message(conversation_id, "assistant", "persisted", db_path=db)
    conversations.add_attachment(conversation_id, "evidence.txt", b"private bytes", db_path=db)
    with conversations._database(db) as connection:
        connection.execute(
            "INSERT INTO tool_steps(conversation_id,message_id,tool,status,started_at) "
            "VALUES(?,?,?,?,?)",
            (conversation_id, message["id"], "read_text_file", "pending", "2026-12-03T00:00:00+00:00"),
        )

    before = storage_status(db_path=db)
    assert before["integrity"] == "ok"
    assert before["size_bytes"] > 0
    assert before["free_bytes"] > 0
    assert (before["conversations"], before["messages"], before["attachments"], before["tool_steps"]) == (1, 1, 1, 1)

    assert delete_conversation(conversation_id, db_path=db)
    after = storage_status(db_path=db)
    assert (after["conversations"], after["messages"], after["attachments"], after["tool_steps"]) == (0, 0, 0, 0)



def test_restore_accepts_canonical_version_three_backup(tmp_path):
    from notx.conversations import restore_conversations

    source_db = tmp_path / "source.sqlite3"
    conversation_id = create_conversation("canonical v3", db_path=source_db)
    append_message(conversation_id, "assistant", "preserved", db_path=source_db)
    backup = backup_conversations(tmp_path / "canonical-backup.sqlite3", db_path=source_db)

    restored = restore_conversations(backup, db_path=tmp_path / "restored.sqlite3")
    assert get_conversation(conversation_id, db_path=restored)["messages"][0]["content"] == "preserved"


def test_restore_rejects_backup_missing_messages_role_check(tmp_path):
    from notx.conversations import restore_conversations

    source_db = tmp_path / "source.sqlite3"
    create_conversation("tamper schema", db_path=source_db)
    backup = backup_conversations(tmp_path / "tampered-backup.sqlite3", db_path=source_db)

    # Alter only the messages.role CHECK expression in sqlite_schema. Columns,
    # indexes, foreign keys, data and every other table definition stay intact.
    with sqlite3.connect(backup) as connection:
        connection.execute("PRAGMA writable_schema = ON")
        changed = connection.execute(
            "UPDATE sqlite_schema SET sql=replace(sql, ?, '') "
            "WHERE type='table' AND name='messages'",
            (" CHECK(role IN ('user','assistant','system'))",),
        )
        assert changed.rowcount == 1
        connection.execute("PRAGMA schema_version = 999")
        connection.execute("PRAGMA writable_schema = OFF")

    destination = tmp_path / "restored.sqlite3"
    with pytest.raises(ValueError, match="CHECK constraints"):
        restore_conversations(backup, db_path=destination)
    assert not destination.exists()


@pytest.mark.parametrize("role", ["Assistant", "assist ant"])
def test_restore_preserves_case_and_spacing_in_role_constraint(tmp_path, role):
    from contextlib import closing
    from notx.conversations import restore_conversations

    source = tmp_path / "original"
    create_conversation(db_path=source)
    with closing(sqlite3.connect(source)) as original:
        schema = "\n".join(original.iterdump())
    backup = tmp_path / "incompatible"
    with closing(sqlite3.connect(backup)) as other:
        other.executescript(schema.replace("'assistant'", repr(role)))
    destination = tmp_path / "restored"
    with pytest.raises(ValueError, match="CHECK constraints"):
        restore_conversations(backup, db_path=destination)
    assert not destination.exists()


def test_restore_rejects_extra_uniqueness_that_prevents_normal_messages(tmp_path):
    from contextlib import closing
    from notx.conversations import restore_conversations

    backup = tmp_path / "incompatible.sqlite"
    create_conversation(db_path=backup)
    with closing(sqlite3.connect(backup)) as db:
        db.execute("CREATE UNIQUE INDEX one_per_role ON messages(role)")
    destination = tmp_path / "restored.sqlite"
    with pytest.raises(ValueError, match="unique indexes"):
        restore_conversations(backup, db_path=destination)
    assert not destination.exists()


def test_restore_rejects_attachment_that_cannot_be_exported(tmp_path):
    from contextlib import closing
    from notx import conversations

    backup = tmp_path / "source"
    cid = create_conversation(db_path=backup)
    with closing(sqlite3.connect(backup)) as db:
        db.execute("INSERT INTO attachments(conversation_id,name,data) VALUES(?,?,?)",
                   (cid, "note.txt", "stored as SQL TEXT"))
        db.commit()
    destination = tmp_path / "restored"
    with pytest.raises(ValueError, match="attachment"):
        conversations.restore_conversations(backup, db_path=destination)
    assert not destination.exists()


def test_invalid_local_attachment_is_rejected_before_export(tmp_path):
    from contextlib import closing
    from notx import conversations

    path = tmp_path / "history"
    cid = create_conversation(db_path=path)
    with closing(sqlite3.connect(path)) as db:
        aid = db.execute("INSERT INTO attachments(conversation_id,name,data) VALUES(?,?,?)",
                         (cid, "note.txt", "not bytes")).lastrowid
        db.commit()
    with pytest.raises(ValueError, match="attachment"):
        conversations.read_attachment(cid, aid, db_path=path)
