"""Provider adapters using Python's standard library; redirects are rejected."""
from __future__ import annotations

import ipaddress
import json
import re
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


def _is_loopback(host: str | None) -> bool:
    if host == "localhost":
        return True
    if not host or "%" in host:
        return False
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def _validate_base_url(name: str, url: str) -> None:
    parsed = urlsplit(url)
    if parsed.scheme not in ("https", "http") or not parsed.hostname or parsed.query or parsed.fragment:
        raise ValueError("Provider base URL must be a valid HTTP(S) URL.")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("Do not put credentials in the provider URL.")
    if any(ord(c) < 33 or ord(c) == 127 for c in url) or "\\" in url:
        raise ValueError("Provider base URL contains invalid characters.")
    # Use only unambiguous host[:port] or [IPv6][:port] authorities.
    if not re.fullmatch(r"(?:\[[0-9a-fA-F:.]+\]|[a-zA-Z0-9_.-]+)(?::[0-9]+)?", parsed.netloc):
        raise ValueError("Provider base URL has an invalid host or port.")
    if parsed.port == 0:  # accessing .port also validates its range
        raise ValueError("Provider base URL has an invalid port.")
    local = _is_loopback(parsed.hostname)
    if name == "local" and (not local or parsed.hostname == "localhost"):
        raise ValueError("The local provider requires a numeric loopback endpoint, such as 127.0.0.1 or [::1].")
    if parsed.scheme == "http" and not local:
        raise ValueError("HTTP is allowed only for localhost providers; use HTTPS otherwise.")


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
        _validate_base_url(normalized, url)
    return ProviderSettings(normalized, model.strip(), url)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _post_json(url: str, payload: dict, headers: dict[str, str], timeout: int) -> dict:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", **headers},
        method="POST",
    )
    handlers = [_NoRedirect]
    if _is_loopback(urlsplit(url).hostname):
        # Never let an environment-configured proxy receive local requests.
        handlers.append(urllib.request.ProxyHandler({}))
    opener = urllib.request.build_opener(*handlers)
    try:
        with opener.open(request, timeout=timeout) as response:
            raw = response.read(MAX_PROVIDER_RESPONSE_BYTES + 1)
            if len(raw) > MAX_PROVIDER_RESPONSE_BYTES:
                raise RuntimeError("Provider response exceeded the 2 MB safety limit.")
            result = json.loads(raw.decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if 300 <= exc.code < 400:
            raise RuntimeError("Provider redirected the request; configure the final API endpoint URL.") from None
        raise RuntimeError(f"Provider returned HTTP {exc.code}. Check the provider URL, model, and credentials.") from None
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        reason = getattr(exc, "reason", None)
        if isinstance(reason, str) and reason:
            raise RuntimeError(f"Could not reach AI provider: {reason}") from None
        raise RuntimeError("Could not reach AI provider. Check network and endpoint settings.") from None
    except RuntimeError:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise RuntimeError("Provider returned an invalid JSON response.") from None
    if not isinstance(result, dict):
        raise RuntimeError("Provider returned an unexpected response.")
    return result


def _base_url(settings: dict, name: str) -> str:
    base = str(settings.get("base_url", "")).strip().rstrip("/")
    base = base or DEFAULT_BASE_URLS.get(name, "")
    if not base:
        raise RuntimeError("A base URL is required for this provider.")
    try:
        _validate_base_url(name, base)
    except ValueError as exc:
        raise RuntimeError(str(exc)) from None
    return base


def allows_local_notes(settings: dict) -> bool:
    """Saved memory stays local; a custom or cloud provider never inherits it."""
    if str(settings.get("name", "")).lower() != "local":
        return False
    _base_url(settings, "local")  # Also check already-saved configurations.
    return True


def chat_completion(config: dict, messages: list[dict[str, str]], timeout: int = 90) -> str:
    if timeout <= 0:
        raise ValueError("Provider timeout must be positive.")
    settings = config.get("provider", {})
    name = str(settings.get("name", "none")).lower()
    model = str(settings.get("model", "")).strip()
    key = str(settings.get("api_key", ""))
    if not model or name == "none":
        raise RuntimeError("No AI provider is configured. Run: notx model")
    base = _base_url(settings, name) if name != "none" else ""
    if name == "anthropic":
        if not key:
            raise RuntimeError("Anthropic API key is missing.")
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
        text = "\n".join(
            str(part.get("text", ""))
            for part in result.get("content", [])
            if isinstance(part, dict) and part.get("type") == "text"
        ).strip()
        if not text:
            raise RuntimeError("Provider response did not contain text.")
        return text
    if name not in ("openai", "xai", "custom", "local"):
        raise RuntimeError(f"Provider '{name}' is not supported.")
    if name in ("openai", "xai", "custom") and not key:
        raise RuntimeError("Provider API key is missing.")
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
