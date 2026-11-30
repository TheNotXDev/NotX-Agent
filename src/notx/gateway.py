"""Authenticated localhost HTTP API gateway."""
from __future__ import annotations

import json
import secrets
import socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from .agent import respond
from .config import load_config, update_config
from .safety import require_running


MAX_BODY_BYTES = 1_000_000
MAX_MESSAGES = 40
MAX_MESSAGE_CHARS = 50_000


class Handler(BaseHTTPRequestHandler):
    server_version = "NotXGateway"
    sys_version = ""

    def send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path == "/health":
            self.send_json(200, {"status": "ok", "agent": "NotX"})
        else:
            self.send_json(404, {"error": "not_found"})

    def do_POST(self) -> None:
        if self.path != "/v1/chat/completions":
            self.send_json(404, {"error": "not_found"})
            return
        try:
            cfg = load_config()
            token = cfg.get("gateway", {}).get("api_token", "")
            supplied = self.headers.get("Authorization", "")
            if not token or not secrets.compare_digest(supplied, "Bearer " + token):
                self.send_json(401, {"error": "unauthorized"})
                return
            require_running()
            raw_size = self.headers.get("Content-Length")
            if raw_size is None or not raw_size.isdigit():
                self.send_json(400, {"error": "invalid_content_length"})
                return
            size = int(raw_size)
            if size < 1 or size > MAX_BODY_BYTES:
                self.send_json(413 if size > MAX_BODY_BYTES else 400, {"error": "invalid_body_size"})
                return
            try:
                data = json.loads(self.rfile.read(size).decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self.send_json(400, {"error": "invalid_json"})
                return
            if not isinstance(data, dict):
                self.send_json(400, {"error": "request body must be a JSON object"})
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
            answer = respond(normalized[last_user]["content"], history)
            self.send_json(200, {
                "id": "notx-chat",
                "object": "chat.completion",
                "choices": [{
                    "index": 0,
                    "message": {"role": "assistant", "content": answer},
                    "finish_reason": "stop",
                }],
            })
        except ValueError as exc:
            self.send_json(400, {"error": str(exc)})
        except RuntimeError as exc:
            self.send_json(503, {"error": str(exc)})
        except (BrokenPipeError, ConnectionResetError):
            return

    def log_message(self, fmt, *args):
        print("[NotX API] " + fmt % args)


class IPv6ThreadingHTTPServer(ThreadingHTTPServer):
    address_family = socket.AF_INET6


def serve(host: str = "127.0.0.1", port: int = 8765) -> None:
    if host not in ("127.0.0.1", "localhost", "::1"):
        raise RuntimeError("Gateway is localhost-only in this build.")
    if not 1 <= int(port) <= 65535:
        raise ValueError("Port must be between 1 and 65535.")
    def ensure_token(cfg):
        gateway = cfg.setdefault("gateway", {})
        gateway["api_token"] = gateway.get("api_token") or secrets.token_urlsafe(32)

    updated = update_config(ensure_token)
    token = updated["gateway"]["api_token"]
    server_class = IPv6ThreadingHTTPServer if host == "::1" else ThreadingHTTPServer
    bind_host = "::1" if host == "::1" else ("127.0.0.1" if host == "localhost" else host)
    server = server_class((bind_host, port), Handler)
    server.daemon_threads = True
    print(f"NotX API: http://{host}:{port}\nBearer token (keep private): {token}\nCtrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nNotX API stopped.")
    finally:
        server.server_close()
