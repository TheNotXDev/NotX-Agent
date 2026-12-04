import io

from notx import cli
from notx.setup_menu import choose, CancelSetup


def test_setup_menu_uses_section_flow_on_interactive_terminal(monkeypatch):
    class TTY(io.StringIO):
        def isatty(self):
            return True

    monkeypatch.setattr(cli.sys, "stdin", TTY())
    monkeypatch.setattr(cli.sys, "stdout", TTY())
    monkeypatch.setattr(cli.os, "environ", {"TERM": "xterm"})
    called = []
    monkeypatch.setattr(cli, "_interactive_setup", lambda: called.append(True) or 0)
    monkeypatch.setattr(cli, "_setup_linear", lambda **kwargs: (_ for _ in ()).throw(AssertionError("linear flow used")))

    assert cli._setup() == 0
    assert called == [True]


def test_setup_menu_keeps_numbered_flow_for_non_tty(monkeypatch):
    class NonTTY(io.StringIO):
        def isatty(self):
            return False

    monkeypatch.setattr(cli.sys, "stdin", NonTTY())
    monkeypatch.setattr(cli.sys, "stdout", NonTTY())
    called = []
    monkeypatch.setattr(cli, "_setup_linear", lambda **kwargs: called.append(kwargs) or 0)
    monkeypatch.setattr(cli, "_interactive_setup", lambda: (_ for _ in ()).throw(AssertionError("interactive flow used")))

    assert cli._setup(line=True) == 0
    assert called == [{"line": True}]


def test_interactive_setup_provider_section_saves_and_returns_to_menu(monkeypatch):
    choices = iter(["AI provider & model", "Finish setup"])
    saved = []
    monkeypatch.setattr(cli, "choose", lambda *args, **kwargs: next(choices))
    monkeypatch.setattr(cli, "load_config", lambda: {
        "provider": {"name": "openai", "model": "test-model", "base_url": ""},
        "access": {"mode": "standard"},
    })
    monkeypatch.setattr(cli, "configured_provider", lambda config: type(
        "Provider", (), {"name": "openai", "model": "test-model"}
    )())
    monkeypatch.setattr(cli, "_collect_provider_settings", lambda **kwargs: {
        "name": "local", "model": "qwen", "base_url": "http://127.0.0.1:8080/v1", "api_key": ""
    })
    monkeypatch.setattr(cli, "_save_setup_sections", lambda **kwargs: saved.append(kwargs))
    monkeypatch.setattr(cli, "_print_setup_complete", lambda: None)
    monkeypatch.setattr("notx.environment.detect_environment", lambda: {
        "system": "Linux", "machine": "aarch64", "python_version": "3.11",
        "package_manager": "termux", "available": {},
    })

    assert cli._interactive_setup() == 0
    assert saved == [{
        "provider_update": {
            "name": "local", "model": "qwen",
            "base_url": "http://127.0.0.1:8080/v1", "api_key": "",
        }
    }]


def test_choose_rejects_invalid_default():
    import pytest

    with pytest.raises(ValueError, match="default menu choice"):
        choose("Pick", ("one", "two"), default="missing", line=True)


def test_choose_empty_options_are_rejected():
    import pytest

    with pytest.raises(ValueError, match="at least one option"):
        choose("Pick", (), line=True)
