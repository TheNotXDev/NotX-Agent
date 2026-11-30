import json
import pytest

from notx.access import current_access_mode, set_access_mode
from notx.config import load_config, save_config
from notx.memory import add_note, list_notes
from notx.providers import chat_completion, validate_provider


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
    with pytest.raises(ValueError, match="base URL"):
        validate_provider("custom", "model")


def test_unknown_provider_rejected():
    with pytest.raises(ValueError, match="Unsupported provider"):
        validate_provider("google", "model")


def test_memory_persists(tmp_path, monkeypatch):
    monkeypatch.setattr("notx.memory.CONFIG_DIR", tmp_path)
    monkeypatch.setattr("notx.memory.MEMORY_FILE", tmp_path / "memory.json")
    add_note("test note")
    assert list_notes()[0]["text"] == "test note"


def test_openai_compatible_provider(monkeypatch):
    from notx import providers
    seen = {}
    def fake_post(url, payload, headers, timeout):
        seen.update(url=url, payload=payload, headers=headers)
        return {"choices": [{"message": {"content": "hello from model"}}]}
    monkeypatch.setattr(providers, "_post_json", fake_post)
    result = chat_completion(
        {"provider": {"name": "openai", "model": "test-model", "api_key": "secret"}},
        [{"role": "user", "content": "hello"}],
    )
    assert result == "hello from model"
    assert seen["url"] == "https://api.openai.com/v1/chat/completions"
    assert seen["headers"]["Authorization"] == "Bearer secret"


def test_anthropic_provider(monkeypatch):
    from notx import providers
    seen = {}
    def fake_post(url, payload, headers, timeout):
        seen.update(url=url, payload=payload, headers=headers)
        return {"content": [{"type": "text", "text": "anthropic reply"}]}
    monkeypatch.setattr(providers, "_post_json", fake_post)
    result = chat_completion(
        {"provider": {"name": "anthropic", "model": "claude-test", "api_key": "secret"}},
        [{"role": "system", "content": "Be concise"}, {"role": "user", "content": "hi"}],
    )
    assert result == "anthropic reply"
    assert seen["headers"]["x-api-key"] == "secret"
    assert seen["payload"]["system"] == "Be concise"


def test_safety_stop_blocks_requests(tmp_path, monkeypatch):
    from notx import safety
    monkeypatch.setattr(safety, "STOP_FILE", tmp_path / "STOP")
    safety.emergency_stop()
    assert safety.is_stopped()
    with pytest.raises(RuntimeError, match="stopped"):
        safety.require_running()
    safety.resume()
    safety.require_running()


def test_tool_registry_lists_registered_tools():
    from notx.tools import Tool, list_tools, register
    register(Tool("test_tool_for_registry", "test only", True, lambda: "ok"))
    assert any(item["name"] == "test_tool_for_registry" for item in list_tools())


def test_doctor_reports_platform_and_stop_state():
    from notx.doctor import run_diagnostics
    results = run_diagnostics()
    names = {name for name, _, _ in results}
    assert {"Python", "Platform", "Config directory", "Configuration", "AI provider", "Emergency stop"} <= names


def test_cli_help_and_unknown_provider():
    from notx.cli import main
    with pytest.raises(SystemExit) as exc:
        main(["--help"])
    assert exc.value.code == 0
    assert main(["model", "--provider", "openai"]) == 2
