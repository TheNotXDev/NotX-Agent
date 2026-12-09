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
from urllib.parse import parse_qs, urlsplit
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


@supervised
def _persistent_objective(text, project_id, conversation_id, accepted):
    """Run an objective and persist its user/assistant messages in local history."""
    require_running()
    if not isinstance(text, str) or not text.strip() or len(text) > MAX_MESSAGE_CHARS:
        raise ValueError("invalid_objective")
    if not isinstance(project_id, str) or len(project_id) > 300:
        raise ValueError("invalid_project_id")
    if conversation_id is not None:
        if not isinstance(conversation_id, str) or not conversation_id or len(conversation_id) > 80:
            raise ValueError("invalid_conversation_id")
        record = conversations.get_conversation(conversation_id)
        if record["project_id"] != project_id:
            raise ValueError("conversation_project_mismatch")
        cid = conversation_id
        history = [
            {"role": item["role"], "content": item["content"]}
            for item in record["messages"] if item["role"] in ("user", "assistant")
        ]
    else:
        cid = conversations.create_conversation(text[:80].strip() or "New objective", project_id)
        history = []
    user_message = conversations.append_message(cid, "user", text)
    accepted(cid)
    status = "failed"
    try:
        with record_execution(cid, user_message["id"]) as journal:
            require_running()
            answer = run_objective(text, history)
            journal.verify()
            require_running()
            if not isinstance(answer, str) or not answer.strip():
                raise RuntimeError("objective_unavailable")
            conversations.append_message(cid, "assistant", answer)
            status = "completed"
            return {"conversation_id": cid, "answer": answer, "status": status}
    except (EmergencyStop, ObjectiveDeadline, KeyboardInterrupt):
        status = "interrupted"
        raise
    except ToolDenied:
        status = "blocked"
        raise
    finally:
        if status != "completed":
            conversations.append_message(cid, "system", status)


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

    def _authorized(self) -> bool:
        try:
            cfg = load_config()
            gateway_config = cfg.get("gateway") if isinstance(cfg, dict) else None
            if not isinstance(gateway_config, dict):
                raise ValueError("invalid_gateway_config")
            token = gateway_config.get("api_token", "")
        except (OSError, ValueError, TypeError):
            self.send_json(503, {"error": "local_storage_unavailable"})
            return False
        supplied = self.headers.get("Authorization", "")
        if (not isinstance(token, str) or not token or not token.isascii()
                or not supplied.isascii()
                or not secrets.compare_digest(supplied, "Bearer " + token)):
            self.send_json(401, {"error": "unauthorized"})
            return False
        return True

    def do_GET(self) -> None:
        parsed = urlsplit(self.path)
        path = parsed.path
        if path == "/health":
            self.send_json(200, {"status": "ok", "agent": "NotX"})
            return
        is_run_route = (
            path in {"/v1/runs", "/v1/approvals", "/v1/emergency-stop"}
            or re.fullmatch(r"/v1/runs/[0-9a-fA-F-]{36}(?:/events)?", path)
        )
        if is_run_route:
            if not self._authorized():
                return
            try:
                from .web_api import route_get
                if not route_get(self, path, parsed.query):
                    self.send_json(404, {"error": "not_found"})
            except (OSError, sqlite3.Error):
                self.send_json(503, {"error": "local_storage_unavailable"})
            return
        if not path.startswith("/v1/conversations"):
            self.send_json(404, {"error": "not_found"})
            return
        if not self._authorized():
            return
        try:
            if path == "/v1/conversations":
                query = parse_qs(parsed.query, strict_parsing=False)
                project_values = query.get("project_id")
                limit_values = query.get("limit", ["100"])
                if len(limit_values) != 1 or (project_values is not None and len(project_values) != 1):
                    raise ValueError("invalid_query")
                limit_text = limit_values[0]
                if not limit_text.isascii() or not limit_text.isdecimal() or len(limit_text) > 4:
                    raise ValueError("invalid_limit")
                rows = conversations.list_conversations(
                    project_values[0] if project_values else None, limit=int(limit_text)
                )
                self.send_json(200, {"data": rows})
                return
            prefix = "/v1/conversations/"
            if not path.startswith(prefix):
                self.send_json(404, {"error": "not_found"})
                return
            conversation_id = path[len(prefix):]
            if not conversation_id or "/" in conversation_id or parsed.query:
                self.send_json(400, {"error": "invalid_conversation_id"})
                return
            self.send_json(200, {"data": conversations.get_conversation(conversation_id)})
        except ValueError:
            self.send_json(404, {"error": "conversation_not_found"})
        except (OSError, sqlite3.Error):
            self.send_json(503, {"error": "local_storage_unavailable"})

    def do_DELETE(self) -> None:
        parsed = urlsplit(self.path)
        prefix = "/v1/conversations/"
        if not parsed.path.startswith(prefix):
            self.send_json(404, {"error": "not_found"})
            return
        if not self._authorized():
            return
        conversation_id = parsed.path[len(prefix):]
        if not conversation_id or "/" in conversation_id or parsed.query:
            self.send_json(400, {"error": "invalid_conversation_id"})
            return
        try:
            if not conversations.delete_conversation(conversation_id):
                self.send_json(404, {"error": "conversation_not_found"})
                return
            self.send_json(200, {"deleted": True, "id": conversation_id})
        except (OSError, sqlite3.Error):
            self.send_json(503, {"error": "local_storage_unavailable"})

    def do_POST(self) -> None:
        parsed = urlsplit(self.path)
        path = parsed.path
        allowed = (
            path in {"/v1/chat/completions", "/v1/conversations", "/v1/objectives",
                     "/v1/runs", "/v1/emergency-stop"}
            or re.fullmatch(r"/v1/runs/[0-9a-fA-F-]{36}/cancel", path)
            or re.fullmatch(r"/v1/approvals/[0-9a-f]{32}", path)
        )
        if not allowed or parsed.query:
            self.send_json(404, {"error": "not_found"})
            return
        try:
            if not self._authorized():
                return
            if path == "/v1/conversations":
                raw_size = self.headers.get("Content-Length")
                if len(self.headers.get_all("Content-Length", [])) != 1 or self.headers.get("Transfer-Encoding") is not None or not raw_size or not raw_size.isascii() or not raw_size.isdecimal():
                    self.send_json(400, {"error": "invalid_content_length"})
                    return
                significant = raw_size.lstrip("0")
                size = int(significant or "0") if len(significant) <= len(str(MAX_BODY_BYTES)) else MAX_BODY_BYTES + 1
                if size < 2:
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
                if not isinstance(data, dict) or set(data) - {"title", "project_id"}:
                    self.send_json(400, {"error": "invalid_conversation"})
                    return
                conversation_id = conversations.create_conversation(
                    data.get("title", "New conversation"),
                    data.get("project_id", ""),
                )
                self.send_json(201, {"data": conversations.get_conversation(conversation_id)})
                return
            if path in {"/v1/chat/completions", "/v1/objectives"}:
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
            if (path == "/v1/runs" or path == "/v1/emergency-stop"
                    or re.fullmatch(r"/v1/runs/[0-9a-fA-F-]{36}/cancel", path)
                    or re.fullmatch(r"/v1/approvals/[0-9a-f]{32}", path)):
                from .web_api import route_post
                if not route_post(self, path, data):
                    self.send_json(404, {"error": "not_found"})
                return
            if path == "/v1/objectives":
                if not isinstance(data, dict) or set(data) - {"objective", "project_id", "conversation_id"}:
                    self.send_json(400, {"error": "invalid_objective"})
                    return
                if "objective" not in data:
                    self.send_json(400, {"error": "invalid_objective"})
                    return
                result = _persistent_objective(
                    data.get("objective"), data.get("project_id", ""),
                    data.get("conversation_id"),
                    lambda cid: setattr(self, "_run_id", cid),
                )
                self.send_json(200, result)
                return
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
