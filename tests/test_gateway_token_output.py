from unittest.mock import MagicMock

from notx import cli, config, gateway


def test_gateway_token_not_printed_or_rotated_on_restart(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(config, "CONFIG_DIR", tmp_path)
    monkeypatch.setattr(config, "CONFIG_FILE", tmp_path / "config.json")
    monkeypatch.setattr(gateway, "BoundedThreadingHTTPServer", MagicMock())
    assert cli.main(["gateway"]) == 0
    token = config.load_config()["gateway"]["api_token"]
    assert len(token) >= 32
    assert cli.main(["gateway"]) == 0
    assert config.load_config()["gateway"]["api_token"] == token
    output = capsys.readouterr()
    assert token not in output.out + output.err


def test_gateway_token_rotation_validates_before_save_without_starting_server(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(config, "CONFIG_DIR", tmp_path)
    monkeypatch.setattr(config, "CONFIG_FILE", tmp_path / "config.json")
    server = MagicMock()
    monkeypatch.setattr(gateway, "BoundedThreadingHTTPServer", server)
    token = "synthetic-operator-token-for-testing-only"
    monkeypatch.setattr(cli, "_hidden_secret", lambda prompt: token)
    assert cli.main(["gateway", "--configure-token"]) == 0
    assert config.load_config()["gateway"]["api_token"] == token
    monkeypatch.setattr(cli, "_hidden_secret", lambda prompt: "too-short")
    assert cli.main(["gateway", "--configure-token"]) != 0
    assert config.load_config()["gateway"]["api_token"] == token
    server.assert_not_called()
    output = capsys.readouterr()
    assert token not in output.out + output.err
