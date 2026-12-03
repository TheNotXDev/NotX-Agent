import hashlib
import pytest
from notx import config, model_files


def test_import_is_verified_private_copy_and_removal_is_explicit(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "CONFIG_DIR", tmp_path / "state")
    monkeypatch.setattr(config, "CONFIG_FILE", tmp_path / "state" / "config.json")
    source = tmp_path / "local.gguf"
    raw = b"GGUF\x03\0\0\0" + bytes(32)
    source.write_bytes(raw)
    digest = hashlib.sha256(raw).hexdigest()
    config.load_config()  # Reading approval policy can create the separate config lock.
    before = set(config.CONFIG_DIR.rglob("*"))
    approve = False
    monkeypatch.setattr(model_files, "request_approval", lambda *a, **kw: approve)
    with pytest.raises(PermissionError):
        model_files.import_model(source, digest, "fixture")
    assert set(config.CONFIG_DIR.rglob("*")) == before
    approve = True
    with pytest.raises(ValueError, match="mismatch"):
        model_files.import_model(source, "0"*64, "fixture")
    assert list((config.CONFIG_DIR / "models").iterdir()) == []
    metadata = model_files.import_model(source, digest, "fixture")
    from pathlib import Path
    target = Path(metadata["path"])
    assert target.read_bytes() == raw and metadata["sha256"] == digest
    with pytest.raises(FileExistsError):
        model_files.import_model(source, digest, "fixture")
    approve = False
    with pytest.raises(PermissionError):
        model_files.remove_model(digest)
    approve = True
    model_files.remove_model(digest)
    assert not target.exists() and source.read_bytes() == raw


@pytest.mark.skipif(__import__("os").name != "nt", reason="Windows exclusive publication")
def test_windows_unverified_copy_is_unreadable_and_discarded(tmp_path):
    target = tmp_path / "candidate.gguf"
    with pytest.raises(ValueError, match="interrupted"):
        with model_files._windows_candidate(target) as out:
            out.write(b"partial")
            with pytest.raises(PermissionError):
                target.read_bytes()
            raise ValueError("interrupted")
    assert not target.exists()


def test_preflight_reports_storage_and_memory_without_import(tmp_path, monkeypatch):
    source = tmp_path / "sample.gguf"
    source.write_bytes(b"GGUF" + (3).to_bytes(4, "little") + (1).to_bytes(8, "little") + bytes(12))
    monkeypatch.setattr(config, "CONFIG_DIR", tmp_path / "new" / "state")
    monkeypatch.setattr(model_files, "_available_memory", lambda: 10)
    result = model_files.inspect_model(source)
    assert result["version"] == 3 and result["file_bytes"] == 28
    assert result["available_ram_bytes"] == 10 and result["ram_exceeds_file_size"] is False
    assert result["inference_verified"] is False and not config.CONFIG_DIR.exists()
    monkeypatch.setattr(model_files, "_available_memory", lambda: None)
    assert model_files.inspect_model(source)["ram_exceeds_file_size"] is None
    source.write_bytes(b"not a model")
    with pytest.raises(ValueError):
        model_files.inspect_model(source)
