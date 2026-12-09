# NotX Web local API

This contract is served by the authenticated localhost gateway. It is intended for a same-machine Web client; it is not a remote or LAN API.

## Authentication

All routes below except `GET /health` require:

```http
Authorization: Bearer <gateway token>
```

The token is generated and stored by NotX Agent. Gateway startup never prints it. To intentionally retrieve it for a trusted local Web UI, run `notx gateway --show-token`; this is an explicit secret-disclosure command. Keep it in memory in the Web page and forward it only over the loopback bridge. Never store it in browser storage or log it.

## Health

- `GET /health` — unauthenticated liveness response.

## Conversations

- `POST /v1/conversations` — create a conversation.
  - JSON body: `{"title":"New conversation","project_id":"optional-project-id"}`
  - Returns HTTP 201 with `{"data": <conversation>}`.
- `GET /v1/conversations?project_id=<id>&limit=100` — list conversations, optionally scoped to a project.
  - Limit must be an integer from 1 to 1000.
  - Returns `{"data": [<conversation metadata>, ...]}`.
- `GET /v1/conversations/<id>` — read a conversation and its messages.
- `DELETE /v1/conversations/<id>` — explicitly delete one conversation. Related messages, attachments, run records, event history, and tool-step journal records are removed by SQLite foreign-key cascade.

Conversation data remains local in the Agent's SQLite database. No automatic retention/deletion policy is applied. Project scoping is based on the exact project ID. This is a single-owner local workspace; project IDs are not a multi-user authentication boundary.

## Objective runs

Use the asynchronous run resource for the Web objective composer:

- `POST /v1/runs` — create and queue an objective.
  - JSON body: `{"objective":"Do the work","project_id":"optional-project-id","conversation_id":null}`
  - Omit `conversation_id` to create a new conversation; supply an existing ID to continue it.
  - The existing conversation's project ID must match the supplied project ID. A mismatch is rejected before the objective is queued.
  - Returns HTTP 202 with `{"run":{"id":"...","conversation_id":"...","project_id":"...","status":"queued"}}`.
  - The user objective is durably recorded before a worker can dispatch tools.
- `GET /v1/runs?project_id=<id>&limit=100` — list recent objective runs, optionally scoped to a project. Limit is 1–200.
- `GET /v1/runs/<run-id>` — retrieve the current state, objective, final result (when complete), that run's tool steps, and ordered event history.
- `GET /v1/runs/<run-id>/events?after_id=<event-id>` — retrieve later event records. Event IDs are monotonically increasing within the run's ordered event stream.
- `POST /v1/runs/<run-id>/cancel` with an empty JSON object — request cooperative cancellation. HTTP 202 means the request was accepted; poll the run until it becomes `cancelled` or another terminal state. An in-flight provider request may need to return before the runtime reaches its next cancellation check.
- Run states: `queued`, `running`, `awaiting_approval`, `cancellation_requested`, then `completed`, `failed`, `cancelled`, or `interrupted`. Terminal status is persisted; a gateway restart marks unfinished jobs `interrupted` rather than pretending they resumed.

Run events record state transitions, tool names and tool outcome labels. Tool arguments, tool outputs, approval action text, provider secrets, and raw exception messages are not written to the event log.

## Approval requests

- `GET /v1/approvals?run_id=<run-id>` — list currently pending, in-memory approval requests for a run.
- `POST /v1/approvals/<approval-id>` with `{"decision":"approve"}` or `{"decision":"deny"}` — decide a pending approval.
- The Agent's own access profile and approval policy remain authoritative. The Web page cannot grant new tool permissions or bypass a required approval.
- Pending approval detail is held in gateway memory only. If the gateway restarts, an unfinished run is marked interrupted and the pending approval is not restored.
- Common credential patterns are redacted from approval text. The operator should still inspect the target/action before approving.

## Emergency Stop

- `GET /v1/emergency-stop` — read whether the persistent global stop latch is active.
- `POST /v1/emergency-stop` with an empty JSON object — activate the Agent's persistent global STOP latch. This endpoint remains available while stopped.
- Acknowledgement means the latch was written and new tool steps are prevented. Managed child processes are terminated by the runtime; an in-flight provider HTTP request may not be forcibly interrupted until its bounded request returns.
- Resume remains an explicit local operator action through the Agent CLI; this API does not clear the stop latch.

## Obscura browser readiness

- `GET /v1/browser/status` — inspect whether the pinned Obscura engine is verifiable and whether the current Agent access profile exposes the read-oriented browser tools.
- The response includes `engine`, `version`, `binary_verified`, `tools_enabled`, `access_mode`, `ready`, and the set of browser mutations that always require high-risk approval.
- The endpoint does not launch Obscura or create an MCP session. A real browser session is started separately by the Agent for each objective that actually invokes browser tools.
- A verified binary with Standard access can return `binary_verified=true` and `tools_enabled=false`; that is installed but not ready. Enable Custom `web` access or Full access through the Agent's operator-controlled CLI. The Web page cannot grant this permission.
- No binary filesystem path, provider secret, MCP transport endpoint or session identifier is returned.

## Obscura browser readiness

- `GET /v1/browser/status` — report whether the pinned Obscura executable verifies and whether the current Agent access profile exposes read-oriented browser tools.
- Returns `engine`, `version`, `binary_verified`, `tools_enabled`, `access_mode`, `ready`, and `approval_required_for`.
- The endpoint is authenticated, read-only, and does not launch Obscura or create an MCP session. It does not return the executable path or an MCP transport endpoint.
- A verified binary with Standard access may return `binary_verified=true` and `tools_enabled=false`; that state is installed, but not ready. Custom access must explicitly grant `web`, or the operator may select Full access.
- Click, fill, type and keyboard mutations remain high-risk actions requiring explicit approval regardless of browser readiness.

## Backward-compatible objective/chat routes

- `POST /v1/objectives` — compatibility alias for asynchronous `POST /v1/runs`.
- `POST /v1/chat/completions` — synchronous objective execution through the permission-enforced Agent runtime with an OpenAI-compatible request/response envelope. Its gateway journal record intentionally does not persist prompt/reply text. The response includes `X-NotX-Run-ID`; that header alone does not expose run lifecycle events.

## Limits and safety

- Authenticated routes are localhost-only through the Agent gateway.
- Request bodies are bounded to 1 MB; chat requests are limited to 40 messages and 50,000 characters per message.
- At most four runs execute concurrently; a bounded queue holds up to twenty more.
- Per-objective execution deadline, access profile, tool registry checks, tool approvals, and the global STOP latch are enforced by NotX Agent, not by browser preferences.
- The browser must not mark a run complete until the Agent API returns a terminal state.
- Errors return generic JSON identifiers; local database paths and secrets are not returned.
