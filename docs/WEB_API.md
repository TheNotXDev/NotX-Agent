# NotX Web local API

This contract is served by the authenticated localhost gateway. It is intended for a same-machine Web client; it is not a remote or LAN API.

## Authentication

All routes below except `GET /health` require:

```http
Authorization: Bearer <gateway token>
```

The token is generated and stored by NotX Agent. Keep it in memory in the Web page and forward it only over the loopback bridge. Never store it in browser storage or log it.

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
- `DELETE /v1/conversations/<id>` — explicitly delete one conversation. Related messages, attachments and tool-step journal records are removed by SQLite foreign-key cascade.

Conversation data remains local in the Agent's SQLite database. No automatic retention/deletion policy is applied. Project scoping is based on the exact project ID; callers must not mix project IDs when resuming a conversation.

- `POST /v1/objectives` — run a project-scoped objective and persist its user/assistant messages.
  - JSON body: `{"objective":"Do the work","project_id":"optional-project-id","conversation_id":null}`
  - Omit `conversation_id` to create a new conversation; supply an existing ID to continue it.
  - The existing conversation's project ID must exactly match the supplied project ID.
  - Returns `{"conversation_id":"...","answer":"...","status":"completed"}`; the response also includes `X-NotX-Run-ID`.
  - Failed, blocked or interrupted turns retain the submitted user message and a system status marker.

## Objective execution

- `POST /v1/chat/completions` — synchronous objective execution through the permission-enforced Agent runtime. The request and response keep an OpenAI-compatible envelope. A successful response includes `X-NotX-Run-ID` for the persistent execution journal record.

The chat-completions route creates a gateway journal entry but intentionally does not persist prompt/reply text. Use `/v1/objectives` when persistent conversation history is required. Use the conversation CRUD routes for history management; do not infer a live run-events, approval, cancellation, or streaming API from the run ID header.

## Limits and safety

- Authenticated routes are localhost-only through the Agent gateway.
- Request bodies are bounded to 1 MB; chat requests are limited to 40 messages and 50,000 characters per message.
- Conversation limits are bounded to 1,000 records.
- The emergency stop gates objective execution. Reading or deleting already stored conversation history is a local data operation and does not restart the Agent.
- Errors return generic JSON identifiers; local database paths and secrets are not returned.
