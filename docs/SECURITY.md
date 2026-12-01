# Security model

NotX operates under permissions granted by its operator. Model inference is separate from local command execution.

## Safeguards in this build
- Provider credentials are stored in local configuration, not source files.
- Provider HTTP redirects are rejected and provider response bodies are not copied into user-facing errors.
- Provider URLs reject embedded credentials and non-local plain HTTP endpoints.
- Config and memory files use owner-only permissions where supported.
- Config and memory updates use process-safe locks and atomic file replacement.\n- Objective and tool lifecycle events are written to a bounded local JSONL log with owner-only permissions where supported. Prompts, tool arguments, command text, tool output, and credentials are excluded from the event schema.
- The API gateway binds to loopback and requires a bearer token for chat requests.
- Gateway request bodies and message counts are bounded, a total body-read deadline is enforced, concurrent client handlers are capped, and local storage errors return safe generic responses.
- Terminal commands are passed as argument arrays, not through a shell, and require confirmation. They are disabled in Standard mode; Custom mode requires an explicit per-tool grant, while Full System mode enables the terminal command interface.
- The emergency stop marker blocks new chat/API requests and the terminal runner monitors it to terminate an active command process group.
- Autonomous workspace tools are restricted to the configured workspace, enforce file-size limits, refuse overwrites, and never execute file contents.
- Manual terminal commands use argv arrays without a shell, require terminal access and confirmation, and have a 300-second default timeout. Model-requested terminal commands use argv arrays without a shell, require terminal access, have a 60-second default timeout and bounded captured output, and always require high-risk approval.
- ADB mobile interactions are limited to approved tap, restricted text, and allowlisted key events. The device must be authorized by Android; NotX does not bypass the OS sandbox. These interactions always require high-risk approval.
- Manual and model-requested terminal execution reject non-finite or invalid timeouts; captured tool output is size-bounded.
- Dependency installation validates its timeout and discards package-manager output instead of buffering unbounded logs in memory.
- Model tool calls are handled only by the bounded agent loop. Tool names, argument shapes, access grants, approval risk, emergency-stop state, and output limits are checked before execution.
- SOUL.md is identity guidance only and cannot grant permissions or override the emergency stop.
- Routine-action approval defaults to Always Ask. Always Approval skips routine low/medium-risk prompts only; high/critical actions always require an exact Approve response.
- Unanswered terminal approval prompts retry after five minutes, with three reminders by default, then cancel.
- Discord is an optional chat-only adapter; every request is checked against configured user IDs and optional channel IDs. It does not expose terminal execution.
- Discord sessions are separated by channel and user, bounded to 100 active conversations, and rate-limited per user.
- Local notes are limited to 1,000 entries and 10,000 characters per note.

## Limitations
- The Full System profile is a saved preference, not an OS permission escalation.
- The autonomous tool set is limited to workspace operations, explicitly approved argv-based terminal commands, environment/skill management, and limited ADB interactions; browser automation and broad computer/application control are not implemented.
- The terminal runtime is an interactive foreground session, not a managed daemon/service yet.
- Discord requires the operator to enable Message Content Intent in the Discord Developer Portal. Its bot token is stored in the private local config unless supplied through NOTX_DISCORD_TOKEN.
- The stop marker blocks new NotX requests and the supervised terminal runner monitors active command process groups. It does not currently interrupt an in-progress package installation, Git skill clone, or ADB subprocess.
- The API is local-only. TLS, remote authentication, rate limiting, and deployment hardening are not implemented.
- Do not commit API keys, tokens, passwords, or private configuration.

Run NotX without root unless a task specifically requires it. Review every command before approving it.
