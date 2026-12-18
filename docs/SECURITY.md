# Security model

NotX operates under permissions granted by its operator. Model inference is separate from local command execution.

## Safeguards in this build
- Provider credentials are stored in local configuration, not source files.
- Provider HTTP redirects are rejected and provider response bodies are not copied into user-facing errors.
- Provider URLs reject embedded credentials and non-local plain HTTP endpoints.
- Config and memory files use owner-only permissions where supported.
- Config and memory updates use process-safe locks and atomic file replacement.
- The API gateway binds to loopback and requires a bearer token for chat requests.
- Gateway client reads have a timeout, request bodies and message counts are bounded, and concurrent client handlers are capped.
- Terminal commands are passed as argument arrays, not through a shell, and require confirmation. They are disabled in Standard mode; Custom mode requires an explicit per-tool grant, while Full System mode enables it on supported platforms. Terminal execution stays disabled on Windows.
- The emergency stop marker blocks new chat/API requests and on POSIX the terminal runner monitors it and signals the active command process group. This cannot guarantee cleanup of detached descendants.
- Model responses cannot directly execute registered tools.
- Local notes are limited to 1,000 entries and 10,000 characters per note.

## Limitations
- The Full System profile is a saved preference, not an OS permission escalation.
- Tool registry is a foundation; autonomous tool calling is not enabled.
- The stop marker blocks NotX requests but does not terminate unrelated child processes.
- The API is local-only. TLS, remote authentication, rate limiting, and deployment hardening are not implemented.
- Do not commit API keys, tokens, passwords, or private configuration.

Run NotX without root unless a task specifically requires it. Review every command before approving it.
