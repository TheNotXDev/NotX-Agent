"""Local persistent conversation history with explicit, non-automatic deletion.

Conversation records, messages, profile preferences, and project context are stored
in separate SQLite tables. No retention policy is applied: records remain until
the operator explicitly deletes them.
"""
from __future__ import annotations

from collections import Counter
import json
import os
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterator

from .config import CONFIG_DIR
from .storage import file_lock

DB_PATH = CONFIG_DIR / "conversations.sqlite3"
SCHEMA_VERSION = 3
MAX_ATTACHMENT_BYTES = 8 * 1024 * 1024
_VALID_ATTACHMENT_DATA = "typeof(data) = 'blob' AND length(data) <= ?"
MAX_TITLE_CHARS = 300
MAX_MESSAGE_CHARS = 50_000


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _private_database_file(path: Path) -> None:
    fd = os.open(path, os.O_CREAT | os.O_RDWR, 0o600)
    try:
        if os.name == "posix":
            os.fchmod(fd, 0o600)
    finally:
        os.close(fd)


def _connect(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    _private_database_file(path)
    db = sqlite3.connect(str(path), timeout=15)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.execute("PRAGMA journal_mode = WAL")
    db.execute("PRAGMA busy_timeout = 15000")
    return db


@contextmanager
def _database(path: Path = DB_PATH) -> Iterator[sqlite3.Connection]:
    # Reuse NotX's cross-process lock for schema changes and compound operations.
    with file_lock(path):
        db = _connect(path)
        try:
            _migrate(db)
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()


def _migrate(db: sqlite3.Connection) -> None:
    db.execute("CREATE TABLE IF NOT EXISTS schema_meta (version INTEGER NOT NULL)")
    row = db.execute("SELECT version FROM schema_meta LIMIT 1").fetchone()
    version = 0 if row is None else int(row["version"])
    if version > SCHEMA_VERSION:
        raise RuntimeError("Conversation database was created by a newer NotX version.")
    if version < 1:
        # executescript() commits pending work before the script. Start the
        # transaction inside it so the schema and version roll back together.
        db.executescript("""
            BEGIN IMMEDIATE;
            CREATE TABLE conversations (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                project_id TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE INDEX conversations_project_updated
                ON conversations(project_id, updated_at DESC);
            CREATE TABLE messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
                role TEXT NOT NULL CHECK(role IN ('user','assistant','system')),
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE INDEX messages_conversation_order
                ON messages(conversation_id, id);
            CREATE TABLE user_preferences (
                preference_key TEXT PRIMARY KEY,
                value_json TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE project_context (
                project_id TEXT NOT NULL,
                context_key TEXT NOT NULL,
                value_json TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                PRIMARY KEY(project_id, context_key)
            );
            DELETE FROM schema_meta;
            INSERT INTO schema_meta(version) VALUES (1);
            COMMIT;
        """)

    if version < 2:
        db.executescript("""
            BEGIN IMMEDIATE;
            CREATE TABLE attachments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
                name TEXT NOT NULL,
                data BLOB NOT NULL
            );
            CREATE INDEX attachment_by_conversation ON attachments(conversation_id, id);
            UPDATE schema_meta SET version = 2;
            COMMIT;
        """)


    if version < 3:
        db.executescript("""
            BEGIN IMMEDIATE;
            CREATE TABLE tool_steps (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
                message_id INTEGER NOT NULL REFERENCES messages(id) ON DELETE CASCADE,
                tool TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('pending','completed','failed','blocked','interrupted')),
                started_at TEXT NOT NULL,
                finished_at TEXT
            );
            CREATE INDEX tool_steps_conversation ON tool_steps(conversation_id, id);
            UPDATE schema_meta SET version = 3;
            COMMIT;
        """)


def start_tool_step(conversation_id: str, message_id: int, tool: str) -> int:
    return plan_tool_steps(conversation_id, message_id, [tool])[0]


def plan_tool_steps(conversation_id: str, message_id: int, tools: list[str]) -> list[int]:
    """Save the entire proposed round atomically before its first side effect."""
    if not tools or any(not tool.isidentifier() or len(tool) > 80 for tool in tools):
        raise ValueError("Invalid tool identifier.")
    with _database() as db:
        if not db.execute("SELECT 1 FROM messages WHERE id=? AND conversation_id=? AND role='user'",
                          (message_id, conversation_id)).fetchone():
            raise RuntimeError("The objective message could not be found. No tool action was started.")
        return [db.execute("""
            INSERT INTO tool_steps(conversation_id,message_id,tool,status,started_at)
            VALUES(?,?,?,'pending',?)
        """, (conversation_id, message_id, tool, _now())).lastrowid for tool in tools]


def verified_step_outcomes(conversation_id: str, message_id: int) -> list[tuple[str, str]]:
    with _database() as db:
        return [tuple(row) for row in db.execute(
            "SELECT tool,status FROM tool_steps WHERE conversation_id=? AND message_id=? ORDER BY id",
            (conversation_id, message_id),
        )]


def finish_tool_step(conversation_id: str, step_id: int, status: str) -> None:
    if status not in ("completed", "failed", "blocked", "interrupted"):
        raise ValueError("Invalid final step status.")
    with _database() as db:
        updated = db.execute("""
            UPDATE tool_steps SET status=?,finished_at=?
            WHERE id=? AND conversation_id=? AND status='pending'
        """, (status, _now(), step_id, conversation_id))
        if updated.rowcount != 1:
            raise RuntimeError("The outcome could not be recorded.")


def list_tool_steps(conversation_id: str) -> list[dict]:
    with _database() as db:
        return [dict(row) for row in db.execute("""
            SELECT message_id,tool,status,started_at,finished_at
            FROM (SELECT * FROM tool_steps WHERE conversation_id=? ORDER BY id DESC LIMIT 100)
            ORDER BY id
        """, (conversation_id,))]


def add_attachment(conversation_id: str, name: str, data: bytes, *, db_path: Path = DB_PATH) -> int:
    if (not isinstance(name, str) or not 1 <= len(name) <= 255 or name in (".", "..")
            or any(c in "/\\" or not c.isprintable() for c in name)):
        raise ValueError("Attachment name must be a printable filename.")
    if not isinstance(data, bytes) or len(data) > MAX_ATTACHMENT_BYTES:
        raise ValueError("Attachment must be at most 8 MiB.")
    with _database(db_path) as db:
        if not db.execute("SELECT 1 FROM conversations WHERE id=?", (conversation_id,)).fetchone():
            raise ValueError("Conversation not found.")
        attachment = db.execute("INSERT INTO attachments(conversation_id,name,data) VALUES (?,?,?)",
                                (conversation_id, name, data)).lastrowid
        db.execute("UPDATE conversations SET updated_at=? WHERE id=?", (_now(), conversation_id))
        return attachment


def list_attachments(conversation_id: str, *, db_path: Path = DB_PATH) -> list[dict]:
    with _database(db_path) as db:
        return [dict(row) for row in db.execute(
            "SELECT id,name,length(data) AS size_bytes FROM attachments WHERE conversation_id=? ORDER BY id",
            (conversation_id,))]


def read_attachment(conversation_id: str, attachment_id: int, *, db_path: Path = DB_PATH) -> bytes:
    # SQLite can bind only signed 64-bit row IDs; Python integers are unbounded.
    if type(attachment_id) is not int or not -(2**63) <= attachment_id < 2**63:
        raise ValueError("Attachment not found in this conversation.")
    with _database(db_path) as db:
        row = db.execute(
            f"SELECT CASE WHEN {_VALID_ATTACHMENT_DATA} THEN data END AS data "
            "FROM attachments WHERE conversation_id=? AND id=?",
            (MAX_ATTACHMENT_BYTES, conversation_id, attachment_id),
        ).fetchone()
        if row is None:
            raise ValueError("Attachment not found in this conversation.")
        if row["data"] is None:
            raise ValueError("Invalid stored attachment data.")
        return row["data"]


def create_conversation(title: str = "New conversation", project_id: str = "", *, db_path: Path = DB_PATH) -> str:
    if not isinstance(title, str) or not title.strip() or len(title) > MAX_TITLE_CHARS:
        raise ValueError("Conversation title must be non-empty and within the supported length.")
    if not isinstance(project_id, str):
        raise ValueError("Project ID must be text.")
    conversation_id = str(uuid.uuid4())
    now = _now()
    with _database(db_path) as db:
        db.execute(
            "INSERT INTO conversations(id,title,project_id,created_at,updated_at) VALUES(?,?,?,?,?)",
            (conversation_id, title.strip(), project_id, now, now),
        )
    return conversation_id


def start_gateway_objective() -> tuple[str, int]:
    """Reserve a private journal record for a gateway objective without request text."""
    conversation_id = str(uuid.uuid4())
    now = _now()
    with _database() as db:
        db.execute(
            "INSERT INTO conversations(id,title,project_id,created_at,updated_at) VALUES(?,?,?,?,?)",
            (conversation_id, "Gateway objective", "", now, now),
        )
        row = db.execute(
            "INSERT INTO messages(conversation_id,role,content,created_at) VALUES(?,?,?,?)",
            (conversation_id, "user", "Gateway objective accepted", now),
        )
        return conversation_id, int(row.lastrowid)


def append_message(conversation_id: str, role: str, content: str, *, db_path: Path = DB_PATH) -> dict[str, str | int]:
    if role not in ("user", "assistant", "system"):
        raise ValueError("Message role must be user, assistant, or system.")
    if not isinstance(content, str) or not content.strip() or len(content) > MAX_MESSAGE_CHARS:
        raise ValueError("Message content must be non-empty and within the supported length.")
    now = _now()
    with _database(db_path) as db:
        exists = db.execute("SELECT 1 FROM conversations WHERE id=?", (conversation_id,)).fetchone()
        if exists is None:
            raise ValueError("Conversation not found.")
        cur = db.execute(
            "INSERT INTO messages(conversation_id,role,content,created_at) VALUES(?,?,?,?)",
            (conversation_id, role, content, now),
        )
        db.execute("UPDATE conversations SET updated_at=? WHERE id=?", (now, conversation_id))
        return {"id": int(cur.lastrowid), "role": role, "content": content, "created_at": now}


def get_conversation(conversation_id: str, *, db_path: Path = DB_PATH) -> dict:
    with _database(db_path) as db:
        row = db.execute("SELECT * FROM conversations WHERE id=?", (conversation_id,)).fetchone()
        if row is None:
            raise ValueError("Conversation not found.")
        messages = db.execute(
            "SELECT id,role,content,created_at FROM messages WHERE conversation_id=? ORDER BY id",
            (conversation_id,),
        ).fetchall()
        return {"id": row["id"], "title": row["title"], "project_id": row["project_id"],
                "created_at": row["created_at"], "updated_at": row["updated_at"],
                "messages": [dict(item) for item in messages]}


def list_conversations(project_id: str | None = None, *, limit: int = 100, db_path: Path = DB_PATH) -> list[dict]:
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 1000:
        raise ValueError("Conversation limit must be between 1 and 1000.")
    with _database(db_path) as db:
        if project_id is None:
            rows = db.execute("SELECT * FROM conversations ORDER BY updated_at DESC LIMIT ?", (limit,)).fetchall()
        else:
            rows = db.execute("SELECT * FROM conversations WHERE project_id=? ORDER BY updated_at DESC LIMIT ?", (project_id, limit)).fetchall()
        return [dict(row) for row in rows]


def search_conversations(query: str, project_id: str | None = None, *, limit: int = 100, db_path: Path = DB_PATH) -> list[dict]:
    if not isinstance(query, str) or not query.strip():
        raise ValueError("Search query is required.")
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 1000:
        raise ValueError("Search limit must be between 1 and 1000.")
    pattern = "%" + query.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
    with _database(db_path) as db:
        sql = """SELECT DISTINCT c.* FROM conversations c
                 JOIN messages m ON m.conversation_id=c.id
                 WHERE m.content LIKE ? ESCAPE '\\'"""
        args: list[object] = [pattern]
        if project_id is not None:
            sql += " AND c.project_id=?"
            args.append(project_id)
        sql += " ORDER BY c.updated_at DESC LIMIT ?"
        args.append(limit)
        return [dict(row) for row in db.execute(sql, args).fetchall()]


def delete_conversation(conversation_id: str, *, db_path: Path = DB_PATH) -> bool:
    with _database(db_path) as db:
        cur = db.execute("DELETE FROM conversations WHERE id=?", (conversation_id,))
        return cur.rowcount == 1


def set_user_preference(key: str, value: object, *, db_path: Path = DB_PATH) -> None:
    if not isinstance(key, str) or not key.strip():
        raise ValueError("Preference key is required.")
    encoded = json.dumps(value, ensure_ascii=False)
    with _database(db_path) as db:
        db.execute("""INSERT INTO user_preferences VALUES(?,?,?)
                      ON CONFLICT(preference_key) DO UPDATE SET value_json=excluded.value_json,
                      updated_at=excluded.updated_at""", (key, encoded, _now()))


def get_user_preferences(*, db_path: Path = DB_PATH) -> dict:
    with _database(db_path) as db:
        return {row["preference_key"]: json.loads(row["value_json"])
                for row in db.execute("SELECT preference_key,value_json FROM user_preferences")}


def set_project_context(project_id: str, key: str, value: object, *, db_path: Path = DB_PATH) -> None:
    if not isinstance(project_id, str) or not project_id or not isinstance(key, str) or not key:
        raise ValueError("Project ID and context key are required.")
    with _database(db_path) as db:
        db.execute("""INSERT INTO project_context VALUES(?,?,?,?)
                      ON CONFLICT(project_id,context_key) DO UPDATE SET value_json=excluded.value_json,
                      updated_at=excluded.updated_at""", (project_id, key, json.dumps(value, ensure_ascii=False), _now()))


def get_project_context(project_id: str, *, db_path: Path = DB_PATH) -> dict:
    with _database(db_path) as db:
        return {row["context_key"]: json.loads(row["value_json"])
                for row in db.execute("SELECT context_key,value_json FROM project_context WHERE project_id=?", (project_id,))}


def cleanup_candidates(*, db_path: Path = DB_PATH) -> list[dict]:
    """Suggest at most 25 inactive conversations only under actual storage pressure."""
    import shutil
    from .environment import MIN_FREE_BYTES

    if not db_path.exists() or shutil.disk_usage(db_path.parent).free >= MIN_FREE_BYTES:
        return []
    cutoff = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
    with _database(db_path) as db:
        return [dict(row) for row in db.execute("""
            SELECT id,project_id,updated_at FROM conversations
            WHERE updated_at <= ? ORDER BY updated_at,id LIMIT 25
        """, (cutoff,))]


def storage_status(*, db_path: Path = DB_PATH) -> dict:
    if not db_path.exists():
        return {"path": str(db_path), "exists": False, "size_bytes": 0, "free_bytes": None,
                "integrity": "not_created"}
    import shutil
    try:
        free_bytes = shutil.disk_usage(db_path.parent).free
    except OSError:
        free_bytes = None
    with _database(db_path) as db:
        integrity = db.execute("PRAGMA integrity_check").fetchone()[0]
        counts = {
            "conversations": db.execute("SELECT COUNT(*) FROM conversations").fetchone()[0],
            "messages": db.execute("SELECT COUNT(*) FROM messages").fetchone()[0],
            "attachments": db.execute("SELECT COUNT(*) FROM attachments").fetchone()[0],
            "tool_steps": db.execute("SELECT COUNT(*) FROM tool_steps").fetchone()[0],
        }
    return {"path": str(db_path), "exists": True, "size_bytes": db_path.stat().st_size,
            "free_bytes": free_bytes, "integrity": integrity, **counts}


def backup_conversations(destination: Path, *, db_path: Path = DB_PATH) -> Path:
    destination = Path(destination).expanduser()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with _database(db_path) as source:
        if destination.exists() and destination.samefile(db_path):
            raise ValueError("Backup destination must be a different file from the conversation database.")
        _private_database_file(destination)
        target = sqlite3.connect(str(destination))
        try:
            source.backup(target)
        finally:
            target.close()
    try:
        destination.chmod(0o600)
    except OSError:
        pass
    return destination


def restore_conversations(source: Path, *, db_path: Path = DB_PATH) -> Path:
    """Validate a backup and publish it only into an empty state directory."""
    from contextlib import closing
    from tempfile import TemporaryDirectory
    from time import monotonic

    source = Path(source).expanduser().resolve(strict=True)
    if not source.is_file():
        raise ValueError("Choose a regular conversation backup file.")
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with file_lock(db_path):
        if any(os.path.lexists(str(db_path) + suffix) for suffix in ("", "-wal", "-shm", "-journal")):
            raise ValueError("Restore requires an empty NotX state directory; existing data was not changed.")
        with TemporaryDirectory(prefix=".restore-", dir=db_path.parent) as scratch:
            staged = Path(scratch) / "history.sqlite3"
            _private_database_file(staged)
            deadline = monotonic() + 30
            def copying(status, remaining, total):
                if monotonic() >= deadline:
                    raise TimeoutError("Backup copy timed out.")
            with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as backup, \
                 closing(sqlite3.connect(staged)) as target:
                target.execute("PRAGMA trusted_schema = OFF")
                backup.backup(target, pages=128, progress=copying)
                target.execute("PRAGMA journal_mode = DELETE")
                _validate_restored(target)
            # Do not replace a database that appeared after our initial check.
            os.link(staged, db_path)
    return db_path


def _validate_restored(db: sqlite3.Connection) -> None:
    db.row_factory = sqlite3.Row
    expected = {"schema_meta", "conversations", "messages", "user_preferences", "project_context"}
    schema = db.execute("SELECT name, type, sql FROM sqlite_schema").fetchall()
    if any(row["type"] in ("trigger", "view") or
           (row["sql"] or "").lstrip().upper().startswith("CREATE VIRTUAL TABLE") for row in schema):
        raise ValueError("Backup contains unsupported executable schema objects.")
    tables = {row["name"] for row in schema if row["type"] == "table"}
    if not expected.issubset(tables):
        raise ValueError("This file is not a NotX conversation backup.")
    row = db.execute("SELECT version FROM schema_meta").fetchall()
    if len(row) != 1 or type(row[0]["version"]) is not int or not 1 <= row[0]["version"] <= SCHEMA_VERSION:
        raise ValueError("Unsupported backup schema version.")
    if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok" or db.execute("PRAGMA foreign_key_check").fetchone():
        raise ValueError("Backup did not pass its SQLite integrity checks.")
    _migrate(db)
    # integrity_check tests the schema contained in the backup. It cannot
    # detect an absent constraint. Compare the actual columns and relationships
    # to the current migration output before publishing the staged database.
    from contextlib import closing
    with closing(sqlite3.connect(":memory:")) as reference:
        reference.row_factory = sqlite3.Row
        _migrate(reference)
        for table, in reference.execute("SELECT name FROM sqlite_schema WHERE type='table'"):
            for pragma in ("table_xinfo", "foreign_key_list"):
                query = f"PRAGMA {pragma}({table})"  # table originates in our own schema
                if db.execute(query).fetchall() != reference.execute(query).fetchall():
                    raise ValueError("Backup schema does not match the NotX conversation store.")
            if _unique_indexes(db, table) != _unique_indexes(reference, table):
                raise ValueError("Backup unique indexes do not match the NotX conversation store.")
        expected_checks = {
            row["name"]: _check_constraints(row["sql"])
            for row in reference.execute("SELECT name, sql FROM sqlite_schema WHERE type='table'")
        }
        actual_checks = {
            row["name"]: _check_constraints(row["sql"])
            for row in db.execute("SELECT name, sql FROM sqlite_schema WHERE type='table'")
            if row["name"] in expected_checks
        }
        if actual_checks != expected_checks:
            raise ValueError("Backup CHECK constraints do not match the NotX conversation store.")
    if db.execute(f"SELECT 1 FROM attachments WHERE NOT ({_VALID_ATTACHMENT_DATA}) LIMIT 1",
                  (MAX_ATTACHMENT_BYTES,)).fetchone():
        raise ValueError("Backup contains invalid attachment data.")


def _unique_indexes(db: sqlite3.Connection, table: str) -> Counter:
    """Compare enforced uniqueness without depending on generated index names."""
    indexes = db.execute(
        'SELECT name, origin, partial FROM pragma_index_list(?) WHERE "unique" = 1', (table,)
    ).fetchall()
    return Counter(
        (origin, partial, tuple(map(tuple, db.execute(
            'SELECT cid, "desc", coll FROM pragma_index_xinfo(?) WHERE "key" = 1 ORDER BY seqno',
            (name,),
        ))))
        for name, origin, partial in indexes
    )


def _check_constraints(create_sql: str | None) -> tuple[tuple[str, ...], ...]:
    """Compare canonical CHECK tokens; quoted values are data, not keywords."""
    import re

    tokens = []
    for match in re.finditer(
        r"""\s+|--[^\n]*|/\*.*?\*/|'(?:''|[^'])*'|"(?:""|[^"])*"|`(?:``|[^`])*`|\[[^\]]*\]|[\w$]+|.""",
        create_sql or "", flags=re.DOTALL,
    ):
        token = match[0]
        if token.isspace() or token.startswith(("--", "/*")):
            continue
        tokens.append(token.lower() if token.isascii() and token.isidentifier() else token)

    expressions = []
    i = 0
    while i < len(tokens) - 1:
        if tokens[i:i + 2] != ["check", "("]:
            i += 1
            continue
        i += 2
        start, depth = i, 1
        while i < len(tokens) and depth:
            depth += (tokens[i] == "(") - (tokens[i] == ")")
            i += 1
        if depth:
            raise ValueError("Backup contains a malformed CHECK constraint.")
        expressions.append(tuple(tokens[start:i - 1]))
    return tuple(expressions)
