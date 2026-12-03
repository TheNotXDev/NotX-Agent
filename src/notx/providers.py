"""Provider adapters using Python's standard library; redirects are rejected."""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from urllib.parse import urlsplit

MAX_PROVIDER_RESPONSE_BYTES = 2_000_000

BUILTIN_PROVIDERS = ("openai", "anthropic", "xai", "custom", "local")
DEFAULT_BASE_URLS = {
    "openai": "https://api.openai.com/v1",
    "xai": "https://api.x.ai/v1",
    "anthropic": "https://api.anthropic.com",
    "local": "http://127.0.0.1:8080/v1",
}


@dataclass(frozen=True)
class ProviderSettings:
    name: str
    model: str
    base_url: str = ""
    api_key: str = ""


def validate_provider(name: str, model: str, base_url: str = "") -> ProviderSettings:
    normalized = name.strip().lower()
    if normalized not in BUILTIN_PROVIDERS:
        raise ValueError(f"Unsupported provider '{name}'. Choose: {', '.join(BUILTIN_PROVIDERS)}")
    if not model.strip():
        raise ValueError("A model name is required.")
    url = base_url.strip()
    if normalized == "custom" and not url:
        raise ValueError("Custom providers require an API base URL.")
    if url:
        if not url.isascii() or any(ord(c) <= 32 or ord(c) == 127 for c in url):
            raise ValueError("Provider URL contains unsupported characters.")
        parsed = urlsplit(url)
        if parsed.scheme not in ("https", "http") or not parsed.hostname or parsed.query or parsed.fragment or "?" in url or "#" in url:
            raise ValueError("Provider base URL must be a valid HTTP(S) URL.")
        _ = parsed.port  # Validate numeric port and range before saving settings.
        if parsed.username is not None or parsed.password is not None:
            raise ValueError("Do not put credentials in the provider URL.")
        if parsed.scheme == "http" and parsed.hostname not in ("localhost", "127.0.0.1", "::1"):
            raise ValueError("HTTP is allowed only for localhost providers; use HTTPS otherwise.")
    return ProviderSettings(normalized, model.strip(), url)


class _ProviderHTTPError(RuntimeError):
    """A provider HTTP failure with a sanitized message."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _send_http(url: str, payload: dict, headers: dict[str, str], timeout: int) -> dict:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", **headers},
        method="POST",
    )
    opener = urllib.request.build_opener(_NoRedirect)
    try:
        with opener.open(request, timeout=timeout) as response:
            raw = response.read(MAX_PROVIDER_RESPONSE_BYTES + 1)
            if len(raw) > MAX_PROVIDER_RESPONSE_BYTES:
                raise RuntimeError("Provider response exceeded the 2 MB safety limit.")
            result = json.loads(raw.decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if 300 <= exc.code < 400:
            raise RuntimeError("Provider redirected the request; configure the final API endpoint URL.") from None
        if exc.code in (402, 429):
            raise _ProviderHTTPError(f"Provider returned HTTP {exc.code}. Check available credit, quota and rate limits. No automatic retry or provider switch.") from None
        raise _ProviderHTTPError(f"Provider returned HTTP {exc.code}. Check the provider URL, model, and credentials.") from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise RuntimeError("Could not reach AI provider. Check network and endpoint settings.") from None
    except RuntimeError:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise RuntimeError("Provider returned an invalid JSON response.") from None
    if not isinstance(result, dict):
        raise RuntimeError("Provider returned an unexpected response.")
    return result


def _post_json(url: str, payload: dict, headers: dict[str, str], timeout: int) -> dict:
    """Keep blocking DNS, TLS and response reads cancellable on every platform."""
    import math
    import subprocess
    import sys
    import time
    from concurrent.futures import ThreadPoolExecutor
    from .safety import require_running

    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("Provider timeout must be finite and positive.")
    request = json.dumps([url, payload, headers, timeout]).encode()
    require_running()
    deadline = time.monotonic() + timeout
    # Credentials and request content travel only over a private pipe. The
    # isolated worker returns JSON, never executable IPC.
    with subprocess.Popen(
        [sys.executable, "-I", __file__], stdin=subprocess.PIPE,
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
    ) as worker, ThreadPoolExecutor(max_workers=1) as io:
        exchange = io.submit(worker.communicate, request)
        try:
            while not exchange.done():
                require_running()
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise RuntimeError("Provider request timed out.")
                try:
                    exchange.result(timeout=min(0.1, remaining))
                except TimeoutError:
                    continue
            raw, _ = exchange.result()
            require_running()
        finally:
            if worker.poll() is None:
                worker.kill()
        if worker.returncode:
            raise RuntimeError("Provider request could not be completed.")
        reply = json.loads(raw)
        if "error" in reply:
            raise (_ProviderHTTPError if reply.get("http_error") else RuntimeError)(reply["error"])
        return reply["result"]


def configured_provider(config: dict) -> ProviderSettings:
    """Validate saved fields before display or transport; never echo their values on error."""
    raw = config.get("provider", {}) if isinstance(config, dict) else None
    if not isinstance(raw, dict):
        raise RuntimeError("Provider configuration must be an object.")
    name, model, base, key = (raw.get(k, default) for k, default in (
        ("name", "none"), ("model", ""), ("base_url", ""), ("api_key", "")))
    if not all(isinstance(value, str) for value in (name, model, base, key)):
        raise RuntimeError("Invalid provider configuration: name, model, URL and credential must be text.")
    if name == "none":
        return ProviderSettings("none", "")
    try:
        settings = validate_provider(name, model, base)
    except ValueError:
        raise RuntimeError("Invalid provider name, model or endpoint. Reconfigure with notx model.") from None
    if settings.name != "local" and not key:
        raise RuntimeError("Provider API key is missing.")
    if any(not 33 <= ord(c) <= 126 for c in key):
        raise RuntimeError("Invalid provider credential. Reconfigure with notx model.")
    return ProviderSettings(settings.name, settings.model, settings.base_url, key)


def _anthropic_text(block: dict) -> str:
    text = block.get("text")
    if not isinstance(text, str):
        raise RuntimeError("Provider returned an invalid text block.")
    return text


def chat_completion(config: dict, messages: list[dict[str, str]], timeout: int = 90) -> str:
    if timeout <= 0:
        raise ValueError("Provider timeout must be positive.")
    from .safety import remaining_objective_seconds
    remaining = remaining_objective_seconds()
    if remaining is not None:
        timeout = min(timeout, remaining)
    settings = configured_provider(config)
    name, model, key = settings.name, settings.model, settings.api_key
    if name == "none":
        raise RuntimeError("No AI provider is configured. Run: notx model")
    base = (settings.base_url or DEFAULT_BASE_URLS.get(name, "")).rstrip("/")
    if name == "anthropic":
        system = "\n\n".join(m["content"] for m in messages if m.get("role") == "system")
        turns = [
            {"role": m["role"], "content": m["content"]}
            for m in messages
            if m.get("role") in ("user", "assistant")
        ]
        if not turns:
            raise RuntimeError("At least one user or assistant message is required.")
        payload = {"model": model, "max_tokens": 1200, "messages": turns}
        if system:
            payload["system"] = system
        endpoint = base + "/v1/messages" if not base.endswith("/v1") else base + "/messages"
        result = _post_json(
            endpoint,
            payload,
            {"x-api-key": key, "anthropic-version": "2023-06-01"},
            timeout,
        )
        if not isinstance(result.get("content"), list):
            raise RuntimeError("Provider returned invalid content.")
        text = "\n".join(
            _anthropic_text(part)
            for part in result.get("content", [])
            if isinstance(part, dict) and part.get("type") == "text"
        ).strip()
        if not text:
            raise RuntimeError("Provider response did not contain text.")
        return text
    if name not in ("openai", "xai", "custom", "local"):
        raise RuntimeError(f"Provider '{name}' is not supported.")
    headers = {"Authorization": f"Bearer {key}"} if key else {}
    result = _post_json(
        base + "/chat/completions",
        {"model": model, "messages": messages, "temperature": 0.7},
        headers,
        timeout,
    )
    try:
        message = result["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        raise RuntimeError("Provider response did not contain a chat completion.") from None
    if not isinstance(message, str) or not message.strip():
        raise RuntimeError("Provider returned an empty chat completion.")
    return message.strip()


def chat_completion_turn(
    config: dict,
    messages: list[dict],
    tools: list[dict],
    timeout: int = 90,
) -> dict:
    """Return assistant text and normalized tool calls for supported providers."""
    if timeout <= 0:
        raise ValueError("Provider timeout must be positive.")
    from .safety import remaining_objective_seconds
    remaining = remaining_objective_seconds()
    if remaining is not None:
        timeout = min(timeout, remaining)
    settings = configured_provider(config)
    name, model, key = settings.name, settings.model, settings.api_key
    if name == "none":
        raise RuntimeError("No AI provider is configured. Run: notx model")
    base = (settings.base_url or DEFAULT_BASE_URLS.get(name, "")).rstrip("/")
    if not isinstance(tools, list) or not tools:
        raise ValueError("At least one tool schema is required.")

    if name == "anthropic":
        system = "\n\n".join(str(m.get("content", "")) for m in messages if m.get("role") == "system")
        turns = []
        for item in messages:
            role = item.get("role")
            if role == "system":
                continue
            if role == "tool":
                turns.append({
                    "role": "user",
                    "content": [{
                        "type": "tool_result",
                        "tool_use_id": item.get("tool_call_id", ""),
                        "content": str(item.get("content", "")),
                    }],
                })
            elif role == "assistant" and item.get("tool_calls"):
                blocks = []
                if item.get("content"):
                    blocks.append({"type": "text", "text": str(item["content"])})
                for call in item["tool_calls"]:
                    function = call.get("function", {})
                    try:
                        arguments = json.loads(function.get("arguments", "{}"))
                    except (TypeError, json.JSONDecodeError):
                        arguments = {}
                    blocks.append({
                        "type": "tool_use",
                        "id": call.get("id", ""),
                        "name": function.get("name", ""),
                        "input": arguments,
                    })
                turns.append({"role": "assistant", "content": blocks})
            elif role in ("user", "assistant"):
                turns.append({"role": role, "content": str(item.get("content", ""))})
        anthropic_tools = []
        for schema in tools:
            function = schema.get("function", {})
            anthropic_tools.append({
                "name": function.get("name", ""),
                "description": function.get("description", ""),
                "input_schema": function.get("parameters", {"type": "object", "properties": {}}),
            })
        payload = {"model": model, "max_tokens": 1600, "messages": turns, "tools": anthropic_tools}
        if system:
            payload["system"] = system
        endpoint = base + "/v1/messages" if not base.endswith("/v1") else base + "/messages"
        result = _post_json(
            endpoint, payload,
            {"x-api-key": key, "anthropic-version": "2023-06-01"},
            timeout,
        )
        text_parts = []
        calls = []
        if not isinstance(result.get("content"), list):
            raise RuntimeError("Provider returned invalid content.")
        for block in result["content"]:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "text":
                text_parts.append(_anthropic_text(block))
            elif block.get("type") == "tool_use":
                calls.append({
                    "id": str(block.get("id", "")),
                    "name": str(block.get("name", "")),
                    "arguments": block.get("input", {}),
                })
        return {"content": "\n".join(text_parts).strip(), "tool_calls": calls}

    if name not in ("openai", "xai", "custom", "local"):
        raise RuntimeError(f"Provider '{name}' does not support tool calling.")
    headers = {"Authorization": f"Bearer {key}"} if key else {}
    try:
        result = _post_json(
            base + "/chat/completions",
            {"model": model, "messages": messages, "tools": tools, "tool_choice": "auto"},
            headers,
            timeout,
        )
    except _ProviderHTTPError as exc:
        raise RuntimeError(f"Provider request with tool calling failed: {exc}") from exc
    try:
        message = result["choices"][0]["message"]
    except (KeyError, IndexError, TypeError):
        raise RuntimeError("Provider response did not contain an assistant message.") from None
    if not isinstance(message, dict):
        raise RuntimeError("Provider returned an invalid assistant message.")
    calls = []
    raw_calls = message.get("tool_calls")
    if raw_calls is not None and not isinstance(raw_calls, list):
        raise RuntimeError("Provider returned malformed tool calls.")
    for call in raw_calls or []:
        if not isinstance(call, dict) or not isinstance(call.get("function"), dict):
            raise RuntimeError("Provider returned a malformed tool call.")
        function = call.get("function", {})
        try:
            arguments = json.loads(function.get("arguments", "{}"))
        except (TypeError, json.JSONDecodeError):
            arguments = None
        calls.append({
            "id": str(call.get("id", "")),
            "name": str(function.get("name", "")),
            "arguments": arguments,
        })
    content = message.get("content")
    if content is not None and not isinstance(content, str):
        raise RuntimeError("Provider returned an unsupported assistant content format.")
    return {"content": (content or "").strip(), "tool_calls": calls}



def verify_provider(config: dict | None = None) -> dict[str, str]:
    """Make one small, explicit connectivity/model check using saved settings."""
    if config is None:
        from .config import load_config
        config = load_config()
    settings = configured_provider(config)
    name, model = settings.name, settings.model
    if name == "none":
        raise RuntimeError("No AI provider is configured. Configure one with: notx model --provider PROVIDER --name MODEL")
    from .safety import supervised
    reply = supervised(chat_completion)(
        config,
        [{"role": "user", "content": "Reply with exactly: NotX provider connection verified."}],
        timeout=20,
    )
    return {"provider": name, "model": model, "response": reply[:500], "status": "verified"}


if __name__ == "__main__":
    import sys
    try:
        answer = {"result": _send_http(*json.load(sys.stdin.buffer))}
    except RuntimeError as exc:
        answer = {"error": str(exc), "http_error": isinstance(exc, _ProviderHTTPError)}
    print(json.dumps(answer, ensure_ascii=True))
