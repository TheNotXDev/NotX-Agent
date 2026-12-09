"""Authenticated local Web API orchestration for objective runs.

The browser is a control surface only. Tool permissions, provider credentials,
execution and the global stop latch remain owned by the NotX Agent runtime.
"""
from __future__ import annotations

import re
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import parse_qs, urlsplit

from . import conversations, safety
from .access import ToolDenied
from .agent import run_objective
from .approvals import gateway_approval_ask
from .execution_journal import record_execution
from .safety import EmergencyStop, ObjectiveCancelled, ObjectiveDeadline

MAX_ACTIVE_RUNS = 4
MAX_QUEUED_RUNS = 20
MAX_APPROVALS = 32
APPROVAL_WAIT_SECONDS = 300
RUN_WORKERS = ThreadPoolExecutor(max_workers=MAX_ACTIVE_RUNS, thread_name_prefix="notx-web-run")
_RUN_LOCK = threading.RLock()
_ACTIVE_RUNS: set[str] = set()


def _redact_approval_action(value: str) -> str:
    """Keep approval details useful while masking common credential formats."""
    value = re.sub(r"(?i)(bearer\s+)[A-Za-z0-9._~+/-]+=*", r"\1[REDACTED]", value)
    value = re.sub(
        r"""(?i)(api[-_ ]?key|access[-_ ]?token|refresh[-_ ]?token|bot[-_ ]?token|password|secret)(["']?\s*[:=]\s*["']?)[^\s,"']+""",
        r"\1\2[REDACTED]", value,
    )
    return value[:4000]

class ApprovalBroker:
    """Ephemeral, bounded approval queue. Approval details are never written to disk."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._pending: dict[str, dict] = {}

    def ask(self, run_id: str, action: str, risk: str, prompt: str, timeout_seconds: int) -> str | None:
        with self._lock:
            if len(self._pending) >= MAX_APPROVALS:
                return None
            approval_id = uuid.uuid4().hex
            request = {
                "id": approval_id, "run_id": run_id, "action": _redact_approval_action(action),
                "risk": risk, "prompt": _redact_approval_action(prompt),
                "created_at": conversations._now(), "event": threading.Event(), "decision": None,
            }
            self._pending[approval_id] = request
        deadline = time.monotonic() + min(max(1, timeout_seconds), APPROVAL_WAIT_SECONDS)
        try:
            conversations.update_objective_run(run_id, "awaiting_approval")
            conversations.append_run_event(run_id, "approval.requested", {
                "risk": risk, "approval_id": approval_id, "status": "requested",
            })
            while not request["event"].wait(0.1):
                safety.require_running()
                if time.monotonic() >= deadline:
                    return None
            safety.require_running()
            decision = request["decision"]
            conversations.append_run_event(run_id, "approval.resolved", {
                "risk": risk, "approval_id": approval_id,
                "status": "approved" if decision else "denied",
            })
            return "Approve" if decision and risk in ("high", "critical") else ("yes" if decision else "Cancel")
        finally:
            with self._lock:
                self._pending.pop(approval_id, None)
            try:
                current = conversations.get_objective_run(run_id)["status"]
                if current == "awaiting_approval":
                    conversations.update_objective_run(run_id, "running")
            except (ValueError, RuntimeError):
                pass

    def list_pending(self, run_id: str | None = None) -> list[dict]:
        with self._lock:
            values = list(self._pending.values())
            return [{
                "id": item["id"], "run_id": item["run_id"], "action": item["action"],
                "risk": item["risk"], "prompt": item["prompt"], "created_at": item["created_at"],
            } for item in values if run_id is None or item["run_id"] == run_id]

    def decide(self, approval_id: str, decision: str) -> dict:
        if decision not in ("approve", "deny"):
            raise ValueError("Decision must be approve or deny.")
        with self._lock:
            item = self._pending.get(approval_id)
            if item is None:
                raise ValueError("Approval is no longer pending.")
            if item["decision"] is not None:
                raise ValueError("Approval has already been decided.")
            item["decision"] = decision == "approve"
            item["event"].set()
            return {"id": approval_id, "run_id": item["run_id"],
                    "status": "approved" if item["decision"] else "denied"}

    def cancel_run(self, run_id: str) -> None:
        with self._lock:
            items = [x for x in self._pending.values() if x["run_id"] == run_id]
            for item in items:
                item["decision"] = False
                item["event"].set()


_APPROVALS = ApprovalBroker()


def initialize_gateway() -> int:
    """Reconcile persisted runs after process restart; no unfinished work auto-resumes."""
    with _RUN_LOCK:
        _ACTIVE_RUNS.clear()
    return conversations.recover_orphaned_runs()


def submit_objective(data: dict) -> dict:
    safety.require_running()
    if not isinstance(data, dict):
        raise ValueError("Request body must be an object.")
    objective = data.get("objective")
    project_id = data.get("project_id")
    conversation_id = data.get("conversation_id")
    if set(data) - {"objective", "project_id", "conversation_id"}:
        raise ValueError("Unsupported objective request field.")
    with _RUN_LOCK:
        if len(_ACTIVE_RUNS) >= MAX_ACTIVE_RUNS + MAX_QUEUED_RUNS:
            raise OverflowError("NotX is at its objective queue limit.")
        run = conversations.create_objective_run(
            objective, project_id=project_id, conversation_id=conversation_id,
        )
        _ACTIVE_RUNS.add(run["id"])
    try:
        RUN_WORKERS.submit(_execute_run, run)
    except RuntimeError:
        with _RUN_LOCK:
            _ACTIVE_RUNS.discard(run["id"])
        conversations.finish_objective_run(run["id"], "failed", code="internal_error")
        raise
    return {
        "id": run["id"], "conversation_id": run["conversation_id"],
        "project_id": run["project_id"], "status": "queued",
        "created_at": run["created_at"],
    }


def _execute_run(run: dict) -> None:
    run_id = run["id"]
    status = "failed"
    code = "internal_error"
    result = None
    try:
        current = conversations.get_objective_run(run_id)
        if current["status"] == "cancellation_requested":
            status, code = "cancelled", "request_cancelled"
            return
        try:
            conversations.update_objective_run(run_id, "running")
        except ValueError:
            latest = conversations.get_objective_run(run_id)
            if latest["status"] == "cancellation_requested":
                raise ObjectiveCancelled("Objective cancellation requested.") from None
            raise
        with safety.objective_scope(run_id):
            with record_execution(run["conversation_id"], run["message_id"], run_id=run_id):
                with gateway_approval_ask(
                    lambda action, risk, prompt, timeout:
                        _APPROVALS.ask(run_id, action, risk, prompt, timeout)
                ):
                    result = run_objective(run["objective"], run["history"])
                    safety.require_running()
        latest = conversations.get_objective_run(run_id)
        if latest["status"] == "cancellation_requested":
            raise ObjectiveCancelled("Objective cancellation requested.")
        safety.require_running()
        status, code = "completed", None
    except ObjectiveCancelled:
        status, code = "cancelled", "request_cancelled"
    except EmergencyStop:
        status, code = "interrupted", "emergency_stop"
    except ObjectiveDeadline:
        status, code = "failed", "deadline_exceeded"
    except ToolDenied:
        status, code = "failed", "permission_denied"
    except (ValueError, RuntimeError, OSError):
        status, code = "failed", "objective_unavailable"
    except Exception:
        # Do not persist raw exception text: provider and tool errors may contain secrets.
        status, code = "failed", "internal_error"
    finally:
        try:
            conversations.finish_objective_run(run_id, status, result_text=result, code=code)
        except Exception:
            # A failed durable final write must never be presented as successful.
            try:
                conversations.update_objective_run(run_id, "interrupted", code="internal_error")
            except Exception:
                pass
        _APPROVALS.cancel_run(run_id)
        safety.clear_objective_cancel(run_id)
        with _RUN_LOCK:
            _ACTIVE_RUNS.discard(run_id)


def cancel_run(run_id: str) -> dict:
    run = conversations.get_objective_run(run_id)
    if run["status"] in {"completed", "failed", "cancelled", "interrupted"}:
        return {"id": run_id, "status": run["status"], "cancellation_requested": False}
    updated = conversations.update_objective_run(run_id, "cancellation_requested", code="request_cancelled")
    if updated["status"] != "cancellation_requested":
        return {"id": run_id, "status": updated["status"], "cancellation_requested": False}
    safety.request_objective_cancel(run_id)
    _APPROVALS.cancel_run(run_id)
    return {"id": run_id, "status": "cancellation_requested", "cancellation_requested": True}


def emergency_stop() -> dict:
    safety.emergency_stop()
    return {"status": "stopped", "latched": True, "prevents_new_tool_steps": True}


def browser_status(config: dict | None = None) -> dict:
    """Report the pinned engine binary and runtime access-profile readiness without launching it."""
    from .browser import BrowserToolError, resolve_obscura_binary
    from .config import load_config
    from .tool_runtime import available_tools

    config = load_config() if config is None else config
    access = config.get("access", {}) if isinstance(config, dict) else {}
    mode = access.get("mode", "standard") if isinstance(access, dict) else "standard"
    names = {
        item.get("function", {}).get("name")
        for item in available_tools(config)
        if isinstance(item, dict) and isinstance(item.get("function"), dict)
    }
    enabled = {"browser_navigate", "browser_snapshot"}.issubset(names)
    try:
        resolve_obscura_binary(config)
        verified = True
    except BrowserToolError:
        verified = False
    return {
        "engine": "Obscura",
        "version": "0.2.8",
        "binary_verified": verified,
        "tools_enabled": enabled,
        "access_mode": mode if mode in {"standard", "custom", "full"} else "unknown",
        "ready": verified and enabled,
        "approval_required_for": (
            ["browser_click", "browser_fill", "browser_type", "browser_press_key"]
            if enabled else []
        ),
    }


def route_get(handler, path: str, query: str) -> bool:
    params = parse_qs(query, keep_blank_values=True)
    if path == "/v1/browser/status":
        if query:
            handler.send_json(400, {"error": "invalid_query"})
        else:
            handler.send_json(200, browser_status())
        return True
    if path == "/v1/runs":
        project = params.get("project_id", [None])[0]
        try:
            limit = int(params.get("limit", ["100"])[0])
            runs = conversations.list_objective_runs(project_id=project, limit=limit)
        except (TypeError, ValueError):
            handler.send_json(400, {"error": "invalid_request"})
            return True
        handler.send_json(200, {"runs": runs})
        return True
    if path == "/v1/approvals":
        run_id = params.get("run_id", [None])[0]
        handler.send_json(200, {"approvals": _APPROVALS.list_pending(run_id)})
        return True
    if path == "/v1/emergency-stop":
        handler.send_json(200, {"stopped": safety.is_stopped()})
        return True
    match = re.fullmatch(r"/v1/runs/([0-9a-fA-F-]{36})(?:/(events))?", path)
    if match:
        run_id, events = match.group(1), match.group(2)
        try:
            if events:
                after_id = int(params.get("after_id", ["0"])[0])
                items = conversations.get_run_events(run_id, after_id=after_id)
                handler.send_json(200, {"events": items})
            else:
                run = conversations.get_objective_run(run_id)
                run["tool_steps"] = [
                    item for item in conversations.list_tool_steps(run["conversation_id"])
                    if item["message_id"] == run["message_id"]
                ]
                run["events"] = conversations.get_run_events(run_id)
                handler.send_json(200, {"run": run})
        except ValueError:
            handler.send_json(404, {"error": "not_found"})
        return True
    return False


def route_post(handler, path: str, data: dict) -> bool:
    if path in {"/v1/runs", "/v1/objectives"}:
        try:
            result = submit_objective(data)
        except OverflowError:
            handler.send_json(429, {"error": "objective_queue_full"})
        except (TypeError, ValueError):
            handler.send_json(400, {"error": "invalid_request"})
        else:
            handler.send_json(202, {"run": result})
        return True
    if path == "/v1/emergency-stop":
        if data:
            handler.send_json(400, {"error": "invalid_request"})
        else:
            handler.send_json(200, emergency_stop())
        return True
    match = re.fullmatch(r"/v1/runs/([0-9a-fA-F-]{36})/cancel", path)
    if match:
        if data:
            handler.send_json(400, {"error": "invalid_request"})
            return True
        try:
            result = cancel_run(match.group(1))
        except ValueError:
            handler.send_json(404, {"error": "not_found"})
        else:
            handler.send_json(202 if result["cancellation_requested"] else 200, result)
        return True
    match = re.fullmatch(r"/v1/approvals/([0-9a-f]{32})", path)
    if match:
        try:
            if set(data) != {"decision"} or not isinstance(data["decision"], str):
                raise ValueError("Invalid decision body.")
            result = _APPROVALS.decide(match.group(1), data["decision"])
        except ValueError:
            handler.send_json(409, {"error": "approval_not_pending"})
        else:
            handler.send_json(200, result)
        return True
    return False
