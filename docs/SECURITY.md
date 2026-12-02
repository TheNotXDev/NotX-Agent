# Security model

NotX operates under permissions granted by its operator. Model inference is separate from local command execution.

## Safeguards in this build
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:526129ffe8b88a66c7348f0c0a483cf7d7b634584d5cd531dcbec3fce6d4445c -->

- Provider credentials are stored in plaintext local configuration with owner-only file permissions where supported. Hosted configuration refuses visible-input fallback. Protect this directory and backups; native Windows ACLs depend on the operator’s account and directory.

<!-- /coderabbit-ai-generated:v1 -->
- Provider HTTP redirects are rejected and provider response bodies are not copied into user-facing errors.
- Provider URLs reject embedded credentials and non-local plain HTTP endpoints.
- Config and memory files use owner-only permissions where supported.
- Config and memory updates use process-safe locks and atomic file replacement.
- Objective and tool lifecycle events are written to a bounded local JSONL log with owner-only permissions where supported. Prompts, tool arguments, command text, tool output, and credentials are excluded from the event schema.
- The API gateway binds to loopback and requires a bearer token for chat requests.
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:e0c35df1f46a87896659f1e25522457cc0470829a35b0030708801ec33aae910 -->

- Chat requires one decimal Content-Length (1–1,000,000 bytes); chunked requests are rejected. At most 40 messages of 50,000 characters each are accepted. The server compares the bearer token in constant time. Body reads have a single 10-second deadline; request headers have a socket inactivity timeout, not a total elapsed deadline. Up to 16 handlers run concurrently; the server closes excess connections before dispatch. These limits do not cap total objective execution time. GET /health is public.

<!-- /coderabbit-ai-generated:v1 -->
- Terminal commands are passed as argument arrays, not through a shell, and require confirmation. They are disabled in Standard mode; Custom mode requires an explicit per-tool grant, while Full System mode enables the terminal command interface.
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:7f072fca940a060eb9e7f28851a1c45e35ab7c8e26b097760bfd1a5b1533edfb -->

- STOP blocks new objectives and interrupts local provider I/O and supervised subprocesses. Resume permits new work; an already interrupted objective cannot resume. Closing the local HTTP connection cannot recall an already delivered request or guarantee cancellation of computation at the provider. POSIX interactive commands retain their controlling terminal in a separate process group. The supervisor signals the group and active foreground job, then escalates surviving group members after two seconds. A suspended supervisor acts when resumed.

<!-- /coderabbit-ai-generated:v1 -->
- Autonomous workspace tools are restricted to the configured workspace, enforce file-size limits, refuse overwrites, and never execute file contents.
- Manual terminal commands use argv arrays without a shell, require terminal access and confirmation, and have a 300-second default timeout. Model-requested terminal commands use argv arrays without a shell, require terminal access, have a 60-second default timeout and bounded captured output, and always require high-risk approval.
- ADB mobile interactions are limited to approved tap, restricted text, and allowlisted key events. The device must be authorized by Android; NotX does not bypass the OS sandbox. These interactions always require high-risk approval.
- Manual and model-requested terminal execution reject non-finite or invalid timeouts; captured tool output is size-bounded.
- Dependency installation validates its timeout and runs package-manager commands through the shared STOP-aware process supervisor without buffering package-manager output.
- Model tool calls are handled only by the bounded agent loop. Tool names, argument shapes, access grants, approval risk, emergency-stop state, and output limits are checked before execution.
- SOUL.md is identity guidance only and cannot grant permissions or override the emergency stop.
- Routine-action approval defaults to Always Ask. Always Approval skips routine low/medium-risk prompts only; high/critical actions always require an exact Approve response.
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:235823065aa1fde0352aed6e43e90486b46636845e814dfbb15a6f54d7b0c915 -->

- Unanswered terminal approval prompts retry after five minutes, with three reminders by default, then cancel. Built-in approval prompts require an interactive terminal. Model-requested Git skill installation checks the current grant again after download and before installing the manifest. STOP during package verification reports interruption; it cannot roll back an installation that already changed the host.

<!-- /coderabbit-ai-generated:v1 -->
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:148ae821d2c9da9aa9b7455753417573a533c2ddfb1fa98c64a18b6744dcc2d8 -->

- Discord and Telegram are optional chat-only adapters. Both require a configured user allowlist and can restrict channels or chats. They call the text response path without tool schemas or local dispatch.

<!-- /coderabbit-ai-generated:v1 -->
- Discord sessions are separated by channel and user, bounded to 100 active conversations, and rate-limited per user.
- Local notes are limited to 1,000 entries and 10,000 characters per note.

## Limitations
- The Full System profile is a saved preference, not an OS permission escalation.
- The autonomous tool set is limited to workspace operations, explicitly approved argv-based terminal commands, environment/skill management, and limited ADB interactions; browser automation and broad computer/application control are not implemented.
- The terminal runtime is an interactive foreground session, not a managed daemon/service yet.
- Discord requires the operator to enable Message Content Intent in the Discord Developer Portal. Its bot token is stored in the private local config unless supplied through NOTX_DISCORD_TOKEN.
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:49e99db9d1d42aedc3a01baa1701a2aef321bb4cd2906759cd735b444f528024 -->

- Package installation (600 s default), Git skill clone (120 s), ADB discovery (15 s), ADB commands (20 s default), and captured terminal commands (60 s default) use the managed runner. STOP and timeout produce failure, not a successful tool result. Interrupting a package manager or an ADB request does not roll back changes already made. Windows uses taskkill /T /F; fallback can terminate only the direct child, and Windows tree discovery depends on the leader still existing. Independent sessions, detached processes and remote device work are outside the termination guarantee.

<!-- /coderabbit-ai-generated:v1 -->
- The API is local-only. TLS, remote authentication, rate limiting, and deployment hardening are not implemented.
- Do not commit API keys, tokens, passwords, or private configuration.

Run NotX without root unless a task specifically requires it. Review every command before approving it.
