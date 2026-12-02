# Architecture

## Runtime flow

1. The `notx` command enters through `notx.cli`.
2. Local preferences and provider credentials are loaded from `~/.notx/config.json` (or `NOTX_HOME`).
3. The chat interface calls `agent.respond`.
4. The agent checks the persistent emergency-stop marker, adds the system instruction and recent operator-saved notes, then routes the request to the selected provider adapter.
5. Provider adapters call the provider API and return text to the CLI.
6. `notx run` starts a persistent foreground terminal chat session; `notx start` and `notx chat` are aliases.
7. The optional HTTP gateway exposes the same chat entry point on localhost with a bearer token and forwards bounded user/assistant conversation history.
8. The optional Discord and Telegram adapters forward allowlisted messages to the shared response core. They keep bounded per-user histories and do not execute local tools or terminal commands.

## Main modules

| Module | Responsibility |
|---|---|
| `cli.py` | Commands and interactive user interface |
| `config.py` | Local configuration, secret storage, and locked updates |
| `storage.py` | Cross-platform file locks and atomic JSON/text writes |
| `access.py` | Access-profile preferences and tool allow-list |
| `providers.py` | OpenAI-compatible and Anthropic API adapters |
| `agent.py` | Prompt assembly, memory and SOUL context, chat orchestration |
| `soul.py` | Operator-editable SOUL.md loading |
| `approvals.py` | Routine approval modes, high-risk confirmation, timeout reminders |
| `skills.py` | Local and public-GitHub SKILL.md validation and management |
| `tool_runtime.py` | Workspace tools, permissions, and bounded model tool execution |
| `environment.py` | Host detection and allowlisted package installation |
| `mobile.py` | Restricted ADB device inspection and interaction |
| `memory.py` | Local operator-saved notes, search, and confirmed deletion |
| `safety.py` | Persistent emergency stop |
| `gateway.py` | Authenticated localhost HTTP API with total body-read deadline and bounded concurrency |
| `discord_bot.py` | Optional allowlisted Discord chat interface |
| `telegram_bot.py` | Optional allowlisted Telegram chat interface |
| `mobile.py` | Restricted ADB device inspection and interaction |
| `terminal.py` | Confirmed terminal execution with stop monitoring |
| `tools.py` | Explicit tool registry foundation |
| `doctor.py` | Local environment diagnostics |

## Data locations

- Configuration: `~/.notx/config.json`
- Memory: `~/.notx/memory.json`
- Emergency stop: `~/.notx/STOP`

Set `NOTX_HOME` before starting NotX to use a different data directory. Keep this directory private and backed up securely.

## Current execution boundary

The terminal agent supports a bounded provider tool-call loop for workspace listing, reading, creating new files, and running argv-based terminal commands. Standard mode exposes read-only workspace tools, environment inspection, and installed skill listing; Custom mode requires explicit per-tool grants; Full mode enables all built-in tools. File creation is subject to the routine approval policy; terminal execution is always high-risk and requires explicit approval. The provider adapter normalizes OpenAI-compatible and Anthropic tool-call responses. SOUL.md supplies identity guidance only; access permissions and approval policy are enforced separately. The terminal runtime is a foreground interactive process, not a daemon manager. Discord is an optional chat-only adapter using the same agent core; it cannot execute local terminal commands. Manual terminal commands and model-requested terminal commands both require an explicit access grant and confirmation. The mobile grant allows limited ADB controls: device discovery, device information, and explicitly approved taps. Browser control and full Android workflows remain deferred.

The gateway is loopback-only, limits concurrent handlers and client read time, and bounds request sizes. It is not intended for public hosting.
