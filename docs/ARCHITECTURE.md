<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:d4f3ce958b903e1107ad5998a5a1e80c150504c753b102398951a48e707a2063 -->

# Architecture

## Runtime flow

1. The `notx` command enters through `notx.cli`.
2. Local preferences and provider credentials are loaded from `~/.notx/config.json` (or `NOTX_HOME`).
3. The interactive terminal agent and authenticated gateway call the bounded objective runner in `agent.py`; the interactive persistent chat also coordinates conversation storage and execution journals.
4. Both agent entry points check the persistent emergency-stop marker and assemble system, SOUL, and memory context. The objective entry point additionally enforces access-profile tool schemas, approval checks, bounded execution, and result handling.
5. Provider adapters call the selected provider and normalize text/tool-call responses; the objective loop dispatches only enabled tools and returns a final response.
6. `notx run` starts a persistent foreground terminal chat session; `notx start` and `notx chat` are aliases.
7. The optional HTTP gateway exposes objective execution on localhost with a bearer token and forwards bounded user/assistant conversation history.

## Main modules

| Module | Responsibility |
|---|---|
| `cli.py` | Commands and interactive user interface |
| `config.py` | Local configuration, secret storage, and locked updates |
| `storage.py` | Cross-platform file locks and atomic JSON/text writes |
| `access.py` | Access-profile preferences and tool allow-list |
| `providers.py` | OpenAI-compatible and Anthropic API adapters |
| `agent.py` | Prompt assembly, memory and SOUL context, chat orchestration |
| `conversation_cli.py` | Conversation lifecycle, search, attachment and backup CLI |
| `conversations.py` | SQLite conversation, message, attachment and project-scoped persistence |
| `execution_journal.py` | Durable planned tool identities and observed outcomes |
| `project_packages.py` | Approved offline wheel installation and verification in workspace virtual environments |
| `provider_profiles.py` | Saved, validated provider configuration profiles |
| `model_files.py` | Hash-checked local GGUF import and managed-copy removal |
| `soul.py` | Operator-editable SOUL.md loading |
| `approvals.py` | Routine approval modes, high-risk confirmation, timeout reminders |
| `skills.py` | Local and public-GitHub SKILL.md validation and management |
| `tool_runtime.py` | Built-in handlers, access checks, policy, approvals and bounded tool dispatch |
| `environment.py` | Host detection, allowlisted host package installation and runtime probes |
| `mobile.py` | Restricted ADB device inspection and interaction |
| `memory.py` | Local operator-saved notes, search, and confirmed deletion |
| `safety.py` | Persistent emergency stop and STOP-aware subprocess supervision |
| `gateway.py` | Authenticated localhost HTTP API with total body-read deadline and bounded concurrency |
| `terminal.py` | Confirmed terminal execution with stop monitoring |
| `tools.py` | Single schema/handler registry for built-in objective tools |
| `doctor.py` | Local environment diagnostics |
| `audit.py` | Best-effort, privacy-conscious bounded JSONL event logging |

## Data locations

- Configuration: `~/.notx/config.json`
- Memory: `~/.notx/memory.json`
- Emergency stop: `~/.notx/STOP`
- Event log: `~/.notx/logs/events.jsonl` (rotates to one bounded backup)

Set `NOTX_HOME` before starting NotX to use a different data directory. Keep this directory private and backed up securely.

## Current execution boundary

The objective runner uses the handler-backed built-in tool registry. The current tool set includes workspace listing/reading/creation, argv-based terminal execution, environment inspection and allowlisted installation, instruction-skill operations, and permission-gated ADB actions. Standard mode exposes its allowed baseline; Custom mode requires explicit per-tool grants; Full mode enables the built-in tool set subject to approval and OS permissions. File creation is subject to the routine approval policy; terminal execution is always high-risk and requires explicit approval. The provider adapter normalizes OpenAI-compatible and Anthropic tool-call responses. SOUL.md supplies identity guidance only; access permissions and approval policy are enforced separately. The terminal runtime is a foreground interactive process, not a daemon manager. Manual terminal commands and model-requested terminal commands both require an explicit access grant and confirmation. The current tool set remains deliberately small: browser automation is not implemented, while mobile support is limited to authorized ADB device discovery, basic information, approved taps, restricted text entry, and allowlisted key events.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:91a8d58bfd1b91ca833d751ac14b457311081c0ea265ad3e231b5cd114eafd52 -->

The gateway is loopback-only, limits concurrent handlers and client read time, and bounds request sizes. It is not intended for public hosting.

## Conversation storage

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:3893e2befd0503418e81340724ae38b5897d14eb1e0fca6a35feb42a917bc07d -->

`conversation_cli.py` and the foreground chat use `conversations.py` under the local OS account. SQLite schema v3 includes a tool-step journal and indexes attachment rows by conversation and ID. Foreign keys cascade message, journal and attachment removal. The migrations create the attachment and journal tables transactionally. The SQLite backup includes the content. Project IDs scope chat reopening and search; they are not authentication for different people sharing an OS account. Use separate OS accounts/private state directories for separate operators. Attachments are not included in requests to the provider.

<!-- /coderabbit-ai-generated:v1 -->

`provider_profiles.py` snapshots and explicitly selects validated provider settings in the locked local configuration. Dispatch uses only the active provider. `execution_journal.py` records planned tool identities and observed outcomes without storing raw arguments or tool output. `project_packages.py` installs operator-supplied offline wheels into the workspace virtual environment and verifies the installed distribution.

<!-- /coderabbit-ai-generated:v1 -->


<!-- /coderabbit-ai-generated:v1 -->