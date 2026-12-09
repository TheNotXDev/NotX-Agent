import json
import queue
import subprocess
from pathlib import Path

import pytest

from notx import browser


class FakeStdout:
    def __init__(self):
        self.lines = queue.Queue()

    def readline(self):
        item = self.lines.get(timeout=3)
        return "" if item is None else item

    def __iter__(self):
        while True:
            line = self.readline()
            if not line:
                return
            yield line


class FakeStdin:
    def __init__(self, process):
        self.process = process

    def write(self, value):
        request = json.loads(value)
        method = request.get("method")
        if method == "initialize":
            result = {"protocolVersion": "2024-11-05", "serverInfo": {"name": "obscura", "version": "0.2.8"}}
        elif method == "tools/list":
            result = {"tools": [{"name": name, "inputSchema": {"type": "object"}} for name in (
                "browser_navigate", "browser_snapshot", "browser_close", "browser_click",
                "browser_fill", "browser_type", "browser_press_key", "browser_wait_for",
            )]}
        elif method == "tools/call":
            self.process.calls.append(request["params"])
            result = {"content": [{"type": "text", "text": "ok:" + request["params"]["name"]}]}
        else:
            result = {}
        if "id" in request:
            self.process.stdout.lines.put(json.dumps({"jsonrpc": "2.0", "id": request["id"], "result": result}) + "\n")
        return len(value)

    def flush(self):
        return None


class FakeProcess:
    def __init__(self):
        self.stdout = FakeStdout()
        self.stdin = FakeStdin(self)
        self.calls = []
        self.returncode = None

    def poll(self):
        return self.returncode

    def terminate(self):
        self.returncode = 0
        self.stdout.lines.put(None)

    def wait(self, timeout=None):
        return self.returncode or 0

    def kill(self):
        self.returncode = -9
        self.stdout.lines.put(None)


def test_obscura_mcp_session_is_per_objective_and_uses_browser_tools(monkeypatch, tmp_path):
    fake_processes = []

    def fake_popen(*args, **kwargs):
        process = FakeProcess()
        fake_processes.append(process)
        return process

    monkeypatch.setattr(browser, "resolve_obscura_binary", lambda config: tmp_path / "obscura")
    monkeypatch.setattr(browser.subprocess, "Popen", fake_popen)
    with browser.browser_session_scope():
        assert browser.navigate({"url": "https://example.com", "waitUntil": "load"}, {}) == "ok:browser_navigate"
        assert browser.snapshot({}, {}) == "ok:browser_snapshot"
        assert fake_processes[0].calls[0]["arguments"]["url"] == "https://example.com"
    assert fake_processes[0].returncode == 0
    assert fake_processes[0].calls[-1]["name"] == "browser_close"

    with browser.browser_session_scope():
        assert browser.snapshot({}, {}) == "ok:browser_snapshot"
    assert len(fake_processes) == 2
    assert fake_processes[1].returncode == 0


@pytest.mark.parametrize("url", [
    "file:///etc/passwd",
    "javascript:alert(1)",
    "http://127.0.0.1/",
    "http://10.0.0.1/",
    "http://[::1]/",
    "https://user:password@example.com/",
])
def test_browser_navigation_rejects_non_public_or_credential_urls(url):
    with pytest.raises(ValueError):
        browser._validate_public_url(url)


def test_browser_navigation_requires_http_scheme_and_host():
    with pytest.raises(ValueError):
        browser._validate_public_url("https:///missing-host")


def test_missing_obscura_never_falls_back_to_chromium(monkeypatch, tmp_path):
    monkeypatch.setattr(browser.shutil, "which", lambda name: None)
    monkeypatch.setattr(browser.Path, "home", lambda: tmp_path)
    with pytest.raises(browser.BrowserToolError, match="Chromium is not used as a fallback"):
        browser.resolve_obscura_binary({})


def test_browser_tool_access_profiles_keep_mutations_approval_gated():
    from notx.tool_runtime import available_tools

    standard = {item["function"]["name"] for item in available_tools({"access": {"mode": "standard"}})}
    assert not any(name.startswith("browser_") for name in standard)

    custom = {item["function"]["name"] for item in available_tools({
        "access": {"mode": "custom", "allowed_tools": ["web"]},
    })}
    assert {"browser_navigate", "browser_snapshot", "browser_wait_for", "browser_close",
            "browser_click", "browser_fill", "browser_type", "browser_press_key"} <= custom
