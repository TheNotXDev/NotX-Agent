"""Isolated, per-objective Obscura MCP sessions for browser tools.

The browser engine is the pinned Obscura v0.2.8 binary. No Chromium or
Playwright browser download is used by the Agent runtime.
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
import ipaddress
import json
import os
import queue
import shutil
import subprocess
import threading
import time
import uuid
from urllib.parse import urlsplit

from .config import load_config
from .safety import current_objective_id, require_running

OBSCURA_VERSION = "0.2.8"
REQUEST_TIMEOUT_SECONDS = 30
MAX_TOOL_TEXT_CHARS = 20_000
_SESSION_KEY: ContextVar[str | None] = ContextVar("notx_obscura_session", default=None)
_SESSIONS: dict[str, "ObscuraSession"] = {}
_SESSIONS_LOCK = threading.RLock()


class BrowserToolError(RuntimeError):
    """Safe, user-facing browser runtime failure."""


def _safe_environment() -> dict[str, str]:
    allowed = ("PATH", "HOME", "USERPROFILE", "SYSTEMROOT", "WINDIR",
               "TEMP", "TMP", "TMPDIR", "APPDATA", "LOCALAPPDATA",
               "LANG", "LC_ALL")
    return {key: value for key in allowed if (value := os.environ.get(key))}


def resolve_obscura_binary(config: dict | None = None) -> Path:
    config = config or load_config()
    browser = config.get("browser", {})
    configured = browser.get("executable") if isinstance(browser, dict) else None
    if configured:
        candidate = Path(configured).expanduser()
        if candidate.is_dir():
            candidate = candidate / ("obscura.exe" if os.name == "nt" else "obscura")
        candidate = candidate.resolve()
    else:
        installed = Path.home() / ".notx" / "engines" / "obscura" / OBSCURA_VERSION
        candidate = installed / ("obscura.exe" if os.name == "nt" else "obscura")
        if not candidate.is_file():
            found = shutil.which("obscura")
            if found:
                candidate = Path(found).resolve()
    if not candidate.is_file():
        raise BrowserToolError(
            "Obscura v0.2.8 is not installed. Install the pinned Obscura engine "
            "or set browser.executable in NotX configuration. Chromium is not used as a fallback."
        )
    try:
        result = subprocess.run(
            [str(candidate), "--version"], capture_output=True, text=True,
            timeout=5, check=False, env=_safe_environment(),
        )
    except (OSError, subprocess.TimeoutExpired):
        raise BrowserToolError("The configured Obscura executable could not be verified.") from None
    version_text = (result.stdout or result.stderr or "").strip()
    if result.returncode != 0 or not version_text.startswith("obscura " + OBSCURA_VERSION):
        raise BrowserToolError("NotX requires the pinned Obscura v0.2.8 engine.")
    return candidate


class ObscuraSession:
    def __init__(self, executable: Path, *, stealth: bool = False):
        args = [str(executable), "mcp"]
        if stealth:
            args.append("--stealth")
        try:
            self.process = subprocess.Popen(
                args, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL, text=True, encoding="utf-8",
                errors="replace", bufsize=1, env=_safe_environment(),
            )
        except OSError:
            raise BrowserToolError("Obscura MCP could not be started.") from None
        self._next_id = 0
        self._write_lock = threading.Lock()
        self._pending: dict[int, queue.Queue] = {}
        self._pending_lock = threading.RLock()
        self._closed = False
        self._tools: set[str] = set()
        self._reader = threading.Thread(target=self._read_responses, daemon=True)
        self._reader.start()
        try:
            self._request("initialize", {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "NotX Agent", "version": "1.0"},
            })
            self._notify("notifications/initialized", {})
            listed = self._request("tools/list", {})
            tools = listed.get("tools", []) if isinstance(listed, dict) else []
            self._tools = {
                item["name"] for item in tools
                if isinstance(item, dict) and isinstance(item.get("name"), str)
            }
            required = {"browser_navigate", "browser_snapshot", "browser_close"}
            if not required.issubset(self._tools):
                raise BrowserToolError("The installed Obscura MCP server is missing required browser tools.")
        except Exception:
            self.close()
            raise

    def _read_responses(self) -> None:
        stream = self.process.stdout
        if stream is None:
            return
        try:
            for line in stream:
                try:
                    message = json.loads(line)
                except (TypeError, ValueError):
                    continue
                if not isinstance(message, dict) or "id" not in message:
                    continue
                with self._pending_lock:
                    waiter = self._pending.get(message["id"])
                if waiter is not None:
                    waiter.put(message)
        finally:
            with self._pending_lock:
                pending = list(self._pending.values())
            for waiter in pending:
                waiter.put({"error": {"message": "Obscura MCP process closed."}})

    def _notify(self, method: str, params: dict) -> None:
        if self._closed or self.process.poll() is not None:
            raise BrowserToolError("Obscura MCP session is not running.")
        payload = json.dumps({"jsonrpc": "2.0", "method": method, "params": params},
                             separators=(",", ":"))
        with self._write_lock:
            self.process.stdin.write(payload + "\n")
            self.process.stdin.flush()

    def _request(self, method: str, params: dict) -> dict:
        if self._closed or self.process.poll() is not None:
            raise BrowserToolError("Obscura MCP session is not running.")
        self._next_id += 1
        request_id = self._next_id
        waiter: queue.Queue = queue.Queue(maxsize=1)
        with self._pending_lock:
            self._pending[request_id] = waiter
        payload = json.dumps({
            "jsonrpc": "2.0", "id": request_id, "method": method, "params": params,
        }, separators=(",", ":"))
        try:
            with self._write_lock:
                self.process.stdin.write(payload + "\n")
                self.process.stdin.flush()
            try:
                response = waiter.get(timeout=REQUEST_TIMEOUT_SECONDS)
            except queue.Empty:
                raise BrowserToolError("Obscura did not respond before the browser action timed out.") from None
        except (OSError, BrokenPipeError):
            raise BrowserToolError("The Obscura MCP connection was lost.") from None
        finally:
            with self._pending_lock:
                self._pending.pop(request_id, None)
        if "error" in response:
            error = response["error"]
            message = error.get("message", "Obscura MCP request failed.") if isinstance(error, dict) else "Obscura MCP request failed."
            raise BrowserToolError(str(message)[:500])
        result = response.get("result")
        if not isinstance(result, dict):
            raise BrowserToolError("Obscura returned a malformed MCP response.")
        return result

    def call(self, name: str, arguments: dict | None = None) -> str:
        if name not in self._tools:
            raise BrowserToolError("The requested browser action is not supported by this Obscura build.")
        require_running()
        result = self._request("tools/call", {
            "name": name, "arguments": arguments or {},
        })
        if result.get("isError") is True:
            blocks = result.get("content", [])
            message = " ".join(
                item.get("text", "") for item in blocks
                if isinstance(item, dict) and isinstance(item.get("text"), str)
            )
            raise BrowserToolError((message or "Obscura browser action failed.")[:1000])
        blocks = result.get("content", [])
        text_parts = [
            item["text"] for item in blocks
            if isinstance(item, dict) and item.get("type") == "text" and isinstance(item.get("text"), str)
        ]
        output = "\n".join(text_parts).strip()
        if not output:
            output = json.dumps({"result": "completed"}, ensure_ascii=False)
        return output[:MAX_TOOL_TEXT_CHARS]

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        if self.process.poll() is None:
            try:
                if "browser_close" in self._tools:
                    self._closed = False
                    self.call("browser_close", {})
                    self._closed = True
            except Exception:
                self._closed = True
            try:
                self.process.terminate()
                self.process.wait(timeout=2)
            except (OSError, subprocess.TimeoutExpired):
                try:
                    self.process.kill()
                except OSError:
                    pass


@contextmanager
def browser_session_scope():
    """Give each objective an isolated live browser session."""
    existing = _SESSION_KEY.get()
    key = existing or current_objective_id() or ("objective-" + uuid.uuid4().hex)
    token = _SESSION_KEY.set(key)
    try:
        yield
    finally:
        with _SESSIONS_LOCK:
            session = _SESSIONS.pop(key, None)
        if session is not None:
            session.close()
        _SESSION_KEY.reset(token)


def _session(config: dict) -> ObscuraSession:
    key = _SESSION_KEY.get()
    if not key:
        raise BrowserToolError("Browser tools can only run inside an active NotX objective.")
    with _SESSIONS_LOCK:
        current = _SESSIONS.get(key)
        if current is not None and current.process.poll() is None:
            return current
        browser = config.get("browser", {})
        stealth = browser.get("stealth") is True if isinstance(browser, dict) else False
        current = ObscuraSession(resolve_obscura_binary(config), stealth=stealth)
        _SESSIONS[key] = current
        return current


def _validate_public_url(value: object) -> str:
    if not isinstance(value, str) or len(value) > 4096:
        raise ValueError("Browser URL must be text under 4096 characters.")
    parsed = urlsplit(value.strip())
    if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Browser navigation accepts only public HTTP or HTTPS URLs without embedded credentials.")
    host = parsed.hostname.rstrip(".").lower()
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        address = None
    if address is not None and not address.is_global:
        raise ValueError("Browser navigation to private, loopback or link-local IP addresses is blocked.")
    return value.strip()


def navigate(arguments: dict, config: dict) -> str:
    if set(arguments) - {"url", "waitUntil"} or "url" not in arguments:
        raise ValueError("browser_navigate requires url and optional waitUntil.")
    wait_until = arguments.get("waitUntil", "load")
    if wait_until not in ("load", "domcontentloaded", "networkidle0"):
        raise ValueError("Unsupported browser navigation waitUntil value.")
    return _session(config).call("browser_navigate", {
        "url": _validate_public_url(arguments["url"]), "waitUntil": wait_until,
    })


def snapshot(arguments: dict, config: dict) -> str:
    if set(arguments) - {"max_chars"}:
        raise ValueError("browser_snapshot accepts only max_chars.")
    maximum = arguments.get("max_chars", 4000)
    if not isinstance(maximum, int) or isinstance(maximum, bool) or not 500 <= maximum <= MAX_TOOL_TEXT_CHARS:
        raise ValueError("browser_snapshot max_chars must be between 500 and 20000.")
    return _session(config).call("browser_snapshot", {"max_chars": maximum})


def click(arguments: dict, config: dict) -> str:
    if set(arguments) not in ({"selector"}, {"ref"}):
        raise ValueError("browser_click requires exactly one of selector or ref.")
    value = arguments.get("selector", arguments.get("ref"))
    if not isinstance(value, str) or not value or len(value) > 500:
        raise ValueError("browser_click target must be a non-empty selector or reference.")
    return _session(config).call("browser_click", {"selector" if "selector" in arguments else "ref": value})


def fill(arguments: dict, config: dict) -> str:
    if set(arguments) not in ({"selector", "value"}, {"ref", "value"}):
        raise ValueError("browser_fill requires a selector or ref and a value.")
    target = arguments.get("selector", arguments.get("ref"))
    value = arguments["value"]
    if not isinstance(target, str) or not target or len(target) > 500 or not isinstance(value, str) or len(value) > 10000:
        raise ValueError("browser_fill target or value is invalid.")
    return _session(config).call("browser_fill", {
        "selector" if "selector" in arguments else "ref": target, "value": value,
    })


def type_text(arguments: dict, config: dict) -> str:
    if set(arguments) not in ({"selector", "text"}, {"ref", "text"}):
        raise ValueError("browser_type requires a selector or ref and text.")
    target = arguments.get("selector", arguments.get("ref"))
    text = arguments["text"]
    if not isinstance(target, str) or not target or len(target) > 500 or not isinstance(text, str) or len(text) > 10000:
        raise ValueError("browser_type target or text is invalid.")
    return _session(config).call("browser_type", {
        "selector" if "selector" in arguments else "ref": target, "text": text,
    })


def press_key(arguments: dict, config: dict) -> str:
    if set(arguments) not in ({"key"}, {"key", "selector"}):
        raise ValueError("browser_press_key requires key and optional selector.")
    key = arguments["key"]
    selector = arguments.get("selector")
    if not isinstance(key, str) or not key or len(key) > 40 or (selector is not None and (not isinstance(selector, str) or len(selector) > 500)):
        raise ValueError("browser_press_key arguments are invalid.")
    payload = {"key": key}
    if selector is not None:
        payload["selector"] = selector
    return _session(config).call("browser_press_key", payload)


def wait_for(arguments: dict, config: dict) -> str:
    if set(arguments) - {"selector", "timeout"} or "selector" not in arguments:
        raise ValueError("browser_wait_for requires selector and optional timeout.")
    selector, timeout = arguments["selector"], arguments.get("timeout", 10)
    if not isinstance(selector, str) or not selector or len(selector) > 500:
        raise ValueError("browser_wait_for selector is invalid.")
    if not isinstance(timeout, (int, float)) or isinstance(timeout, bool) or not 0 < timeout <= 30:
        raise ValueError("browser_wait_for timeout must be between 0 and 30 seconds.")
    return _session(config).call("browser_wait_for", {"selector": selector, "timeout": timeout})


def close(arguments: dict, config: dict) -> str:
    if arguments:
        raise ValueError("browser_close takes no arguments.")
    key = _SESSION_KEY.get()
    if key:
        with _SESSIONS_LOCK:
            session = _SESSIONS.pop(key, None)
        if session:
            session.close()
    return json.dumps({"closed": True})
