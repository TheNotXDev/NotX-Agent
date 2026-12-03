<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:bf1720b82b9878de40410f7ee86e5963dc43a284fbd517d0aee793fc3467f574 -->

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
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:540e81270ae78e9232d668dc689f8e49cfdc8f80f52848299b7bc167013002b3 -->

- Emergency STOP blocks new chat and API requests. POSIX commands run in managed process groups; NotX escalates from SIGTERM to SIGKILL when needed. On Windows, NotX creates the child suspended, assigns it to a job and then resumes it. If containment cannot be established the command does not start running.

<!-- /coderabbit-ai-generated:v1 -->
- Autonomous workspace tools are restricted to the configured workspace, enforce file-size limits, refuse overwrites, and never execute file contents.
- Manual terminal commands use argv arrays without a shell, require terminal access and confirmation, and have a 300-second default timeout. Model-requested terminal commands use argv arrays without a shell, require terminal access, have a 60-second default timeout and bounded captured output, and always require high-risk approval.
- ADB mobile interactions are limited to approved tap, restricted text, and allowlisted key events. The device must be authorized by Android; NotX does not bypass the OS sandbox. These interactions always require high-risk approval.
- Manual and model-requested terminal execution reject non-finite or invalid timeouts; captured tool output is size-bounded.
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:73b6ea5d5956d900ce011257d48f7bb2b2e8ce5c89f2c152e70388a07027ac9b -->

- Host package installation and remote skill downloads always need high-risk approval, even in Always Approval mode. Package installation shows the command before approval and uses the STOP-aware supervisor.

<!-- /coderabbit-ai-generated:v1 -->
- Model tool calls are handled only by the bounded agent loop. Tool names, argument shapes, access grants, approval risk, emergency-stop state, and output limits are checked before execution.
- SOUL.md is identity guidance only and cannot grant permissions or override the emergency stop.
- Routine-action approval defaults to Always Ask. Always Approval skips routine low/medium-risk prompts only; high/critical actions always require an exact Approve response.
- Unanswered terminal approval prompts retry after five minutes, with three reminders by default, then cancel.
- Local notes are limited to 1,000 entries and 10,000 characters per note.

## Limitations
- The Full System profile is a saved preference, not an OS permission escalation.
- The autonomous tool set is limited to workspace operations, explicitly approved argv-based terminal commands, environment/skill management, and limited ADB interactions; browser automation and broad computer/application control are not implemented.
- The terminal runtime is an interactive foreground session, not a managed daemon/service yet.
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:8446322c5df9eab34f1dbf230fdb835673b05bb95a5bbf5255519d2c60ba6ec6 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:788e03c5fd81ae6913fc9e94c85d800af39619e35f7a586a21494e6bc8db06f5 -->

- Package, Git, ADB and objective terminal commands share the supervisor. Both manual and managed commands report STOP with exit code 130. On Windows the job remains identifiable after its process leader exits, and closing the supervisor’s job handle terminates remaining members. A process outside the managed group/job is outside this guarantee.

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->
- The API is local-only. TLS, remote authentication, rate limiting, and deployment hardening are not implemented.
- Do not commit API keys, tokens, passwords, or private configuration.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:dba8ee62ec6a867d159f48d2e470026ea01b6d1a9ac0bdc9f3f20a63de3d8607 -->

Run NotX without root unless a task specifically requires it. Review every command before approving it.

## Limits and private storage

The loopback gateway caps concurrent handlers at 16, bodies at 1,000,000 bytes, messages at 40 and each message at 50,000 characters. Header parsing and body reading each have a 10-second deadline. A provider turn has a separate timeout. A bearer token authorizes use of the local objective runner under its current permissions; it does not create a separate OS identity.

POSIX skill installation pins the destination directories during manifest creation and removal. Windows checks links/reparse points, but this audit has no evidence of protection against every concurrent directory replacement on Windows. Keep the skills and state directories writable only by the operator. Configuration and database backups may contain private information; file permissions do not encrypt the contents. Removing a conversation is logical deletion and does not erase backups or guarantee forensic erasure.

<!-- /coderabbit-ai-generated:v1 -->


<!-- /coderabbit-ai-generated:v1 -->