import json

from notx.access import current_access_mode, set_access_mode
from notx.config import CONFIG_FILE, load_config, save_config
from notx.memory import add_note, list_notes
from notx.providers import validate_provider


def test_default_config_and_access(tmp_path, monkeypatch):
    monkeypatch.setattr("notx.config.CONFIG_DIR", tmp_path)
    monkeypatch.setattr("notx.config.CONFIG_FILE", tmp_path / "config.json")
    monkeypatch.setattr("notx.access.load_config", load_config)
    monkeypatch.setattr("notx.access.save_config", save_config)
    assert current_access_mode() == "standard"
    set_access_mode("custom")
    assert current_access_mode() == "custom"


def test_provider_validation():
    settings = validate_provider("openai", "some-model")
    assert settings.name == "openai"
    assert settings.model == "some-model"


def test_custom_provider_requires_url():
    try:
        validate_provider("custom", "model")
    except ValueError as exc:
        assert "base URL" in str(exc)
    else:
        raise AssertionError("Expected custom provider URL validation")


def test_memory_persists(tmp_path, monkeypatch):
    monkeypatch.setattr("notx.memory.CONFIG_DIR", tmp_path)
    monkeypatch.setattr("notx.memory.MEMORY_FILE", tmp_path / "memory.json")
    add_note("test note")
    assert list_notes()[0]["text"] == "test note"
