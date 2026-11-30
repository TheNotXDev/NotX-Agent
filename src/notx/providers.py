"""Synchronous provider adapters using Python's standard library."""
from __future__ import annotations
import json
import urllib.error
import urllib.request
from dataclasses import dataclass

BUILTIN_PROVIDERS = ("openai", "anthropic", "xai", "custom", "local")
DEFAULT_BASE_URLS = {"openai":"https://api.openai.com/v1","xai":"https://api.x.ai/v1","local":"http://127.0.0.1:8080/v1"}

@dataclass(frozen=True)
class ProviderSettings:
    name: str
    model: str
    base_url: str = ""
    api_key: str = ""

def validate_provider(name: str, model: str, base_url: str = "") -> ProviderSettings:
    normalized=name.strip().lower()
    if normalized not in BUILTIN_PROVIDERS:
        raise ValueError(f"Unsupported provider '{name}'. Choose: {', '.join(BUILTIN_PROVIDERS)}")
    if not model.strip(): raise ValueError("A model name is required.")
    if normalized=="custom" and not base_url.strip(): raise ValueError("Custom providers require an API base URL.")
    return ProviderSettings(normalized,model.strip(),base_url.strip())

def _post_json(url: str, payload: dict, headers: dict[str,str], timeout: int) -> dict:
    req=urllib.request.Request(url,data=json.dumps(payload).encode(),headers={"Content-Type":"application/json",**headers},method="POST")
    try:
        with urllib.request.urlopen(req,timeout=timeout) as response: result=json.loads(response.read().decode())
    except urllib.error.HTTPError as exc:
        detail=exc.read().decode(errors="replace")[:1000]
        raise RuntimeError(f"Provider returned HTTP {exc.code}: {detail}") from exc
    except (urllib.error.URLError,TimeoutError,OSError) as exc: raise RuntimeError(f"Could not reach AI provider: {exc}") from exc
    except json.JSONDecodeError as exc: raise RuntimeError("Provider returned invalid JSON.") from exc
    if not isinstance(result,dict): raise RuntimeError("Provider returned an unexpected response.")
    return result

def chat_completion(config: dict, messages: list[dict[str,str]], timeout: int=90) -> str:
    settings=config.get("provider",{})
    name=str(settings.get("name","none")).lower()
    model=str(settings.get("model","")).strip()
    key=str(settings.get("api_key",""))
    base=str(settings.get("base_url","")).strip().rstrip("/")
    if not model: raise RuntimeError("No model is configured. Run: notx model")
    if name=="none": raise RuntimeError("No AI provider is configured. Run: notx model")
    if name=="anthropic":
        if not key: raise RuntimeError("Anthropic API key is missing.")
        system="\n\n".join(m["content"] for m in messages if m.get("role")=="system")
        turns=[{"role":m["role"],"content":m["content"]} for m in messages if m.get("role") in ("user","assistant")]
        payload={"model":model,"max_tokens":1200,"messages":turns}
        if system: payload["system"]=system
        result=_post_json((base or "https://api.anthropic.com")+"/v1/messages",payload,{"x-api-key":key,"anthropic-version":"2023-06-01"},timeout)
        return "\n".join(str(p.get("text","")) for p in result.get("content",[]) if p.get("type")=="text").strip()
    if name not in ("openai","xai","custom","local"): raise RuntimeError(f"Provider '{name}' is not supported.")
    if name in ("openai","xai","custom") and not key: raise RuntimeError("Provider API key is missing.")
    base=base or DEFAULT_BASE_URLS.get(name,"")
    if not base: raise RuntimeError("A base URL is required for this provider.")
    headers={"Authorization":f"Bearer {key}"} if key else {}
    result=_post_json(base+"/chat/completions",{"model":model,"messages":messages,"temperature":0.7},headers,timeout)
    try: return str(result["choices"][0]["message"]["content"]).strip()
    except (KeyError,IndexError,TypeError) as exc: raise RuntimeError("Provider response did not contain a chat completion.") from exc
