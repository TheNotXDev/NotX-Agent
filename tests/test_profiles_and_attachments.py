import json
import os
import sqlite3

import pytest

from notx import cli, config, conversations as store, providers


def test_profile_switch_is_explicit_offline_and_secrets_are_not_displayed(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(config, "CONFIG_FILE", tmp_path / "config.json")
    monkeypatch.setattr(config, "CONFIG_DIR", tmp_path)
    monkeypatch.setattr(cli, "_hidden_secret", lambda _: "synthetic-key")
    monkeypatch.setattr(providers, "_post_json", lambda *a: pytest.fail("unexpected provider request"))
    assert cli.main(["model", "--provider", "openai", "--name", "hosted"]) == 0
    assert cli.main(["profile", "save", "work"]) == 0
    assert cli.main(["model", "--provider", "local", "--name", "offline"]) == 0
    assert cli.main(["profile", "save", "home"]) == 0
    assert cli.main(["profile", "use", "missing"]) != 0
    assert config.load_config()["provider"]["model"] == "offline"
    assert cli.main(["profile", "use", "work"]) == 0
    assert config.load_config()["provider"]["api_key"] == "synthetic-key"
    capsys.readouterr()
    assert cli.main(["profile", "list"]) == 0
    assert json.loads(capsys.readouterr().out) == ["home", "work"]
    monkeypatch.setattr(providers, "_post_json", lambda *a: (_ for _ in ()).throw(RuntimeError("HTTP 429")))
    with pytest.raises(RuntimeError, match="429"):
        providers.verify_provider()
    assert config.load_config()["provider"]["model"] == "hosted"
    assert cli.main(["profile", "remove", "work"]) == 0
    assert cli.main(["profile", "use", "home"]) == 0
    assert config.load_config()["provider"]["api_key"] == ""


def test_attachment_migration_index_recovery_backup_and_cascade(tmp_path):
    db = tmp_path / "history"
    one = store.create_conversation("first", "A", db_path=db)
    two = store.create_conversation("second", "B", db_path=db)
    store.append_message(one, "user", "existing", db_path=db)
    # Restore the exact prior schema layout with existing messages.
    with sqlite3.connect(db) as conn:
        conn.execute("DROP TABLE tool_steps")
        conn.execute("DROP TABLE attachments")
        conn.execute("DROP TABLE run_events")
        conn.execute("DROP TABLE objective_runs")
        conn.execute("UPDATE schema_meta SET version=1")
    data = bytes(range(256))
    attachment = store.add_attachment(one, "sample.bin", data, db_path=db)
    assert store.get_conversation(one, db_path=db)["messages"][0]["content"] == "existing"
    assert store.list_attachments(one, db_path=db) == [{"id": attachment, "name": "sample.bin", "size_bytes": 256}]
    assert store.list_attachments(two, db_path=db) == []
    with pytest.raises(ValueError, match="not found"):
        store.read_attachment(two, attachment, db_path=db)
    backup = store.backup_conversations(tmp_path / "copy", db_path=db)
    assert store.delete_conversation(one, db_path=db)
    assert not store.list_attachments(one, db_path=db)
    assert store.read_attachment(one, attachment, db_path=backup) == data
    if os.name == "posix":
        assert db.stat().st_mode & 0o077 == backup.stat().st_mode & 0o077 == 0
    with sqlite3.connect(db) as conn:
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
        assert not conn.execute("SELECT 1 FROM attachments").fetchall()
    with pytest.raises(ValueError):
        store.add_attachment(two, "../escape", data, db_path=db)
    with pytest.raises(ValueError):
        store.add_attachment(two, "huge", b"x" * (store.MAX_ATTACHMENT_BYTES+1), db_path=db)


@pytest.mark.parametrize("attachment_id", [2**63, -(2**63)-1])
def test_export_out_of_range_attachment_id_leaves_destination_absent(tmp_path, monkeypatch, capsys, attachment_id):
    from notx import conversation_cli

    database = tmp_path / "history"
    cid = store.create_conversation(db_path=database)
    read = store.read_attachment
    monkeypatch.setattr(store, "read_attachment", lambda c, i: read(c, i, db_path=database))
    target = tmp_path / "export"
    assert conversation_cli.main(["export-attachment", cid, str(attachment_id), str(target)]) == 2
    assert "Attachment not found" in capsys.readouterr().err
    assert not target.exists()
