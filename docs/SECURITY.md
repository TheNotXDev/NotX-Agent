# Security model

NotX operates under permissions granted by its operator. Model inference is separate from local command execution.

## Safeguards in this build
- Provider credentials are stored in local configuration, not source files.
- Provider HTTP redirects are rejected and provider response bodies are not copied into user-facing errors.
- Provider URLs reject embedded credentials and non-local plain HTTP endpoints.
- Config and memory files use owner-only permissions where supported.
- Config and memory updates use process-safe locks and atomic file replacement.
- Objective and tool lifecycle events are written to a bounded local JSONL log with owner-only permissions where supported. Prompts, tool arguments, command text, tool output, and credentials are excluded from the event schema.
- The API gateway binds to loopback and requires a bearer token for chat requests.
- Gateway request bodies and message counts are bounded, a total body-read deadline is enforced, concurrent client handlers are capped, and local storage errors return safe generic responses.
- Terminal commands are passed as argument arrays, not through a shell, and require confirmation. They are disabled in Standard mode; Custom mode requires an explicit per-tool grant, while Full System mode enables the terminal command interface.
- The persistent emergency STOP marker blocks new chat/API requests. The supervised terminal runner and shared managed-process runner monitor active child processes; on POSIX they start a new process session, send SIGTERM to the process group, then SIGKILL remaining group members after a grace period. On Windows they request tree termination with `taskkill /T /F`, with direct-child fallback.
- Autonomous workspace tools are restricted to the configured workspace, enforce file-size limits, refuse overwrites, and never execute file contents.
- Manual terminal commands use argv arrays without a shell, require terminal access and confirmation, and have a 300-second default timeout. Model-requested terminal commands use argv arrays without a shell, require terminal access, have a 60-second default timeout and bounded captured output, and always require high-risk approval.
- ADB mobile interactions are limited to approved tap, restricted text, and allowlisted key events. The device must be authorized by Android; NotX does not bypass the OS sandbox. These interactions always require high-risk approval.
- Manual and model-requested terminal execution reject non-finite or invalid timeouts; captured tool output is size-bounded.
- Dependency installation validates its timeout and runs package-manager commands through the shared STOP-aware process supervisor without buffering package-manager output.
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
- The shared managed-process runner is used for package installation, Git skill cloning, ADB device discovery and commands, and model-requested terminal subprocesses. A STOP detected while the direct child is running triggers process-tree termination and a non-success result (exit code 130); each caller raises an error rather than reporting the interrupted operation as successful. The manual terminal runner returns exit code 130 on STOP. POSIX descendants that ignore SIGTERM are escalated to SIGKILL. Windows tree termination relies on `taskkill /T /F`; the descendant-termination regression test passed on GitHub-hosted Windows runners with Python 3.11 and 3.14. If `taskkill` is unavailable or fails, the fallback may only terminate the direct child. These checks do not guarantee behavior under every Windows policy or for detached/escaped descendants. These guarantees apply while the supervised direct child remains active; this is not an OS-wide guarantee against detached or escaped descendants.
- The API is local-only. TLS, remote authentication, rate limiting, and deployment hardening are not implemented.
- Do not commit API keys, tokens, passwords, or private configuration.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:dba8ee62ec6a867d159f48d2e470026ea01b6d1a9ac0bdc9f3f20a63de3d8607 -->

Run NotX without root unless a task specifically requires it. Review every command before approving it.

## Limits and private storage

The loopback gateway caps concurrent handlers at 16, bodies at 1,000,000 bytes, messages at 40 and each message at 50,000 characters. Header parsing and body reading each have a 10-second deadline. A provider turn has a separate timeout. A bearer token authorizes use of the local objective runner under its current permissions; it does not create a separate OS identity.

POSIX skill installation pins the destination directories during manifest creation and removal. Windows checks links/reparse points, but this audit has no evidence of protection against every concurrent directory replacement on Windows. Keep the skills and state directories writable only by the operator. Configuration and database backups may contain private information; file permissions do not encrypt the contents. Removing a conversation is logical deletion and does not erase backups or guarantee forensic erasure.

<!-- /coderabbit-ai-generated:v1 -->
