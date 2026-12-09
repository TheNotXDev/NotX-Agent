"""Authenticated localhost HTTP API gateway."""
from __future__ import annotations

import json
import re
import secrets
import socket
import sqlite3
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from .access import ToolDenied
from .agent import run_objective
from .config import load_config, update_config
from .safety import EmergencyStop, ObjectiveDeadline, require_running, supervised
from . import conversations
from .execution_journal import record_execution


MAX_BODY_BYTES = 1_000_000
MAX_MESSAGES = 40
MAX_MESSAGE_CHARS = 50_000
MAX_CONCURRENT_REQUESTS = 16
CLIENT_IO_TIMEOUT_SECONDS = 10


def _read_request_body(stream, connection, size: int, timeout: int) -> bytes:
    """Read a bounded body under one total deadline, not a fresh timeout per chunk."""
    deadline = time.monotonic() + timeout
    chunks = []
    remaining = size
    while remaining:
        left = deadline - time.monotonic()
        if left <= 0:
            raise TimeoutError("Request body read deadline exceeded.")
        connection.settimeout(left)
        chunk = stream.read1(min(65_536, remaining))
        if not chunk:
            break
        chunks.append(chunk)
        remaining -= len(chunk)
    connection.settimeout(CLIENT_IO_TIMEOUT_SECONDS)
    return b"".join(chunks)


@supervised
def _journaled_objective(text, history, accepted):
    require_running()
    cid, mid = conversations.start_gateway_objective()
    accepted(cid)
    status = "failed"
    try:
        with record_execution(cid, mid) as journal:
            require_running()
            answer = run_objective(text, history)
            journal.verify()
            require_running()
            status = "completed"
    except (EmergencyStop, ObjectiveDeadline, KeyboardInterrupt):
        status = "interrupted"
        raise
    except ToolDenied:
        status = "blocked"
        raise
    finally:
        conversations.append_message(cid, "system", status)
    require_running()
    return answer


class Handler(BaseHTTPRequestHandler):
    server_version = "NotXGateway"
    sys_version = ""

    def setup(self) -> None:
        self.request.settimeout(CLIENT_IO_TIMEOUT_SECONDS)
        super().setup()

    def handle_one_request(self):
        # Bound request-line and header parsing even if bytes arrive continuously.
        self._headers_timer = threading.Timer(CLIENT_IO_TIMEOUT_SECONDS, self._end_header_read)
        self._headers_timer.daemon = True
        self._headers_timer.start()
        try:
            super().handle_one_request()
        finally:
            self._headers_timer.cancel()

    def _end_header_read(self):
        try:
            self.request.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass

    def parse_request(self):
        try:
            return super().parse_request()
        finally:
            self._headers_timer.cancel()

    def send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if run_id := getattr(self, "_run_id", None):
            self.send_header("X-NotX-Run-ID", run_id)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        target = self.path.split("?", 1)
        path = target[0]
        query = target[1] if len(target) == 2 else ""
        if path == "/health" and not query:
            self.send_json(200, {"status": "ok", "agent": "NotX"})
            return
        if not (path == "/v1/runs" or path == "/v1/approvals" or path == "/v1/emergency-stop"
                or re.fullmatch(r"/v1/runs/[0-9a-fA-F-]{36}(?:/events)?", path)):
            self.send_json(404, {"error": "not_found"})
            return
        if not self.authorize():
            return
        try:
            from .web_api import route_get
            if not route_get(self, path, query):
                self.send_json(404, {"error": "not_found"})
        except (OSError, sqlite3.Error):
            self.send_json(503, {"error": "local_storage_unavailable"})

    def authorize(self) -> bool:
        try:
            cfg = load_config()
            token = cfg.get("gateway", {}).get("api_token", "")
            supplied = self.headers.get("Authorization", "")
            valid = (isinstance(token, str) and bool(token) and token.isascii()
                     and supplied.isascii()
                     and secrets.compare_digest(supplied, "Bearer " + token))
        except (AttributeError, OSError, TypeError):
            valid = False
        if not valid:
            self.send_json(401, {"error": "unauthorized"})
            return False
        return True

    def do_POST(self) -> None:
        path = self.path.split("?", 1)[0]
        allowed = (path in {"/v1/chat/completions", "/v1/objectives", "/v1/emergency-stop"}
                   or __import__("re").fullmatch(r"/v1/runs/[0-9a-fA-F-]{36}/cancel", path)
                   or __import__("re").fullmatch(r"/v1/approvals/[0-9a-f]{32}", path))
        if not allowed:
            self.send_json(404, {"error": "not_found"})
            return
        try:
            if not self.authorize():
                return
            if path == "/v1/chat/completions":
                require_running()
            raw_size = self.headers.get("Content-Length")
            if len(self.headers.get_all("Content-Length", [])) != 1 or self.headers.get("Transfer-Encoding") is not None or not raw_size.isascii() or not raw_size.isdecimal():
                self.send_json(400, {"error": "invalid_content_length"})
                return
            significant = raw_size.lstrip("0")
            size = int(significant or "0") if len(significant) <= len(str(MAX_BODY_BYTES)) else MAX_BODY_BYTES + 1
            if size < 1:
                self.send_json(400, {"error": "invalid_body_size"})
                return
            if size > MAX_BODY_BYTES:
                self.send_json(413, {"error": "invalid_body_size"})
                return
            raw_body = _read_request_body(self.rfile, self.connection, size, CLIENT_IO_TIMEOUT_SECONDS)
            if len(raw_body) != size:
                self.send_json(400, {"error": "incomplete_body"})
                return
            try:
                data = json.loads(raw_body.decode("utf-8"))
            except (ValueError, RecursionError):
                self.send_json(400, {"error": "invalid_json"})
                return
            if not isinstance(data, dict):
                self.send_json(400, {"error": "request body must be a JSON object"})
                return
            if path != "/v1/chat/completions":
                from .web_api import route_post
                if not route_post(self, path, data):
                    self.send_json(404, {"error": "not_found"})
                return
            require_running()
            messages = data.get("messages")
            if not isinstance(messages, list) or not messages or len(messages) > MAX_MESSAGES:
                self.send_json(400, {"error": "messages must be a non-empty array of at most 40 items"})
                return
            normalized = []
            for item in messages:
                if not isinstance(item, dict) or item.get("role") not in ("system", "user", "assistant"):
                    self.send_json(400, {"error": "each message must have a supported role"})
                    return
                content = item.get("content")
                if not isinstance(content, str) or len(content) > MAX_MESSAGE_CHARS:
                    self.send_json(400, {"error": "message content must be text within the size limit"})
                    return
                if item["role"] in ("user", "assistant"):
                    normalized.append({"role": item["role"], "content": content})
            user_indexes = [i for i, item in enumerate(normalized) if item["role"] == "user"]
            if not user_indexes or not normalized[user_indexes[-1]]["content"].strip():
                self.send_json(400, {"error": "a non-empty user message is required"})
                return
            last_user = user_indexes[-1]
            history = normalized[:last_user]
            # Keep the OpenAI-compatible request/response envelope and history handling,
            # but route execution through the same permission-enforced objective runtime
            # used by the terminal agent.
            require_running()
            answer = _journaled_objective(normalized[last_user]["content"], history,
                                          lambda cid: setattr(self, "_run_id", cid))
            require_running()
            self.send_json(200, {
                "id": "notx-chat",
                "object": "chat.completion",
                "choices": [{
                    "index": 0,
                    "message": {"role": "assistant", "content": answer},
                    "finish_reason": "stop",
                }],
            })
        except ValueError:
            self.send_json(400, {"error": "invalid_request"})
        except ToolDenied:
            self.send_json(403, {"error": "permission_denied"})
        except EmergencyStop:
            self.send_json(503, {"error": "NotX is stopped"})
        except RuntimeError:
            self.send_json(503, {"error": "objective_unavailable"})
        except (BrokenPipeError, ConnectionResetError):
            return
        except TimeoutError:
            self.send_json(408, {"error": "request_read_timeout"})
        except (OSError, sqlite3.Error):
            self.send_json(503, {"error": "local_storage_unavailable"})
        finally:
            self._run_id = None


class BoundedThreadingHTTPServer(ThreadingHTTPServer):
    """Limit concurrent client handlers to prevent unbounded thread creation."""
    request_queue_size = MAX_CONCURRENT_REQUESTS

    def __init__(self, *args, **kwargs):
        self._request_slots = threading.BoundedSemaphore(MAX_CONCURRENT_REQUESTS)
        super().__init__(*args, **kwargs)

    def process_request(self, request, client_address):
        if not self._request_slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self._request_slots.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._request_slots.release()


class IPv6ThreadingHTTPServer(BoundedThreadingHTTPServer):
    address_family = socket.AF_INET6


def serve(host: str = "127.0.0.1", port: int = 8765) -> None:
    if host not in ("127.0.0.1", "localhost", "::1"):
        raise RuntimeError("Gateway is localhost-only in this build.")
    if not 1 <= int(port) <= 65535:
        raise ValueError("Port must be between 1 and 65535.")

    def ensure_token(cfg):
        gateway = cfg.setdefault("gateway", {})
        if not isinstance(gateway, dict):
            raise RuntimeError("Gateway configuration must be a JSON object.")
        gateway["api_token"] = gateway.get("api_token") or secrets.token_urlsafe(32)

    update_config(ensure_token)
    server_class = IPv6ThreadingHTTPServer if host == "::1" else BoundedThreadingHTTPServer
    bind_host = "::1" if host == "::1" else ("127.0.0.1" if host == "localhost" else host)
    server = server_class((bind_host, port), Handler)
    server.daemon_threads = True
    server.block_on_close = False
    url_host = "[::1]" if host == "::1" else host
    print(f"NotX API: http://{url_host}:{port}\nCtrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nNotX API stopped.")
    finally:
        server.server_close()
