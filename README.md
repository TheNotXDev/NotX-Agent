# NOTX

<p align="center">
  <strong>I don't just process commands.</strong><br>
  <strong>I understand objectives.</strong><br>
  <strong>I plan. I adapt. I execute.</strong>
</p>

<p align="center"><em>A general-purpose AI agent designed to run in your own environment.</em></p>

---

## About

**NotX Agent** is an objective-oriented AI agent project. It provides a local CLI, configurable AI provider connections, persistent operator-saved notes, an authenticated localhost API, access-profile settings, and explicit-confirmation terminal commands.

NotX is designed for environments controlled by its operator, including Linux systems, PCs, laptops, VPS instances, and supported mobile/container environments. Capabilities depend on the host platform, configured provider, installed tools, and permissions explicitly granted by the operator.

## Current project status

The repository contains a working foundation. The following parts are implemented:

- Python package and command-line interface with local diagnostics.\n- Persistent foreground terminal agent session via `notx run` (also `notx start` or `notx chat`).
- First-run setup and local configuration.
- Standard, Custom, and Full System access-profile settings.
- OpenAI-compatible provider adapter for OpenAI, xAI, custom endpoints, and local endpoints.
- Anthropic Messages API adapter.
- Interactive chat with bounded conversation history.
- Local JSON notes memory with search, confirmed deletion, and concurrency-safe updates.
- Authenticated localhost API gateway with bounded request validation and conversation-history forwarding.
- Explicit-confirmation terminal command runner.
- Persistent emergency stop and two-confirmation resume flow.
- Optional Discord chat adapter with explicit user/channel allowlists and per-user conversation sessions.\n- Initial automated tests and GitHub Actions test workflow.

Some planned capabilities are not implemented yet. In particular, autonomous tool calling, browser automation, and advanced system-level orchestration are not available. Discord currently supports allowlisted chat only; it cannot execute terminal commands. The Full System access profile is currently a saved setting and does not grant operating-system permissions.

## Core capabilities

| Area | Current behavior |
|---|---|
| CLI | Setup, status, chat, provider configuration, access settings, memory, gateway, stop/resume |
| AI providers | OpenAI, Anthropic, xAI, custom compatible endpoints, local OpenAI-compatible endpoints |
| Memory | Local operator-saved text notes |
| API | Bearer-token authenticated, localhost-only chat endpoint |
| Terminal | One explicitly supplied command at a time, with confirmation |
| Access profiles | Saves Standard, Custom, or Full System preference |
| Safety | Persistent request stop; two confirmations required to resume |

## Access profiles

- **Standard** — baseline features and explicitly enabled tools.
- **Custom** — intended for integrations selected and individually authorized by the operator.
- **Full System** — records the operator's preference for broader local capabilities. It does not bypass OS permissions or provide automatic root access.

Installing an application does not authorize NotX to access its account or private data. Integrations require an appropriate authorization method, such as OAuth, API credentials, or explicit local permissions.

## AI providers

Provider names accepted by the current CLI:

- `openai`
- `anthropic`
- `xai`
- `custom`
- `local`

Custom endpoints must implement the expected API format. The `local` provider uses an OpenAI-compatible endpoint at `http://127.0.0.1:8080/v1` by default; configure another base URL if your local inference server uses a different address.

Provider API keys and billing accounts are managed by the operator. A ChatGPT subscription does not automatically include API usage. Hosted providers may require a separate API key and billing setup.

## Installation

Requires Python 3.11 or newer.

```sh
git clone https://github.com/TheNotXDev/NotX-Agent.git
cd NotX-Agent
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

For Android Termux-specific commands, see [Termux setup](docs/TERMUX.md). For provider-specific configuration, see [Provider configuration](docs/PROVIDERS.md).

## Quick start

```sh
notx setup
notx status
notx model --provider openai --name YOUR_MODEL_NAME
notx chat
```

The model command securely prompts for the API key using hidden input. API keys are not accepted as command-line arguments.

## CLI reference

| Command | Purpose |
|---|---|
| `notx setup` | First-run access and optional provider setup wizard |
| `notx status` | Show safe local status (never prints API keys) |
| `notx doctor` | Check Python, platform, config, provider, and stop status |
| `notx acc [standard\|custom\|full]` | View or change access-profile setting |
| `notx acc --allow-tool terminal` | Allow terminal in Custom mode |
| `notx acc --revoke-tool terminal` | Revoke terminal permission in Custom mode |
| `notx model` | View provider settings |
| `notx model --provider NAME --name MODEL` | Configure a provider |
| `notx run` / `notx start` / `notx chat` | Start the persistent foreground terminal agent session |\n| `notx discord --configure` | Save Discord bot token and user/channel allowlists |\n| `notx discord` | Run the optional Discord chat interface |
| `notx memory add TEXT` | Save a local note |
| `notx memory list` | List saved notes |
| `notx memory search TEXT` | Search saved notes |
| `notx memory delete NUMBER` | Delete one note after confirmation |
| `notx memory clear` | Clear all notes after confirmation |
| `notx tools` | List registered tools |
| `notx terminal -- COMMAND` | Run one command after confirmation (Full System or explicitly allowed in Custom) |
| `notx gateway` | Start the authenticated local API |
| `notx stop` | Block new NotX chat/API requests |
| `notx resume` | Resume after two confirmations |
| `notx update` | Show source update instructions |

## Local API

The gateway binds to `127.0.0.1` by default and generates a bearer token on startup.

- Health: `GET /health`
- Chat: `POST /v1/chat/completions`

The chat endpoint accepts a JSON body containing a `messages` array with at least one user message. Keep the generated token private. This gateway is not designed for public internet exposure.

## Security and operator control

- API keys and local configuration are stored outside the repository.
- Configuration and memory files use restrictive permissions where supported.
- Terminal commands are executed without a shell and require explicit confirmation.
- The emergency stop blocks new chat/API requests and interrupts an active terminal command where process-group termination is supported.
- Resume requires two separate confirmations.
- Model output cannot automatically execute registered tools in this build.

Read [Security model](docs/SECURITY.md) before enabling local capabilities. See [Architecture](docs/ARCHITECTURE.md) for module responsibilities and runtime flow.

## Development and tests

```sh
python -m compileall -q src
pytest -q
```

Continuous integration runs compilation and automated tests on supported Python versions. Platform-specific behavior must still be tested on the target machine.

## Roadmap

- Stronger provider configuration and diagnostics.
- Permission-enforced tool execution with per-tool approval.
- Supported app integrations with explicit account authorization.
- Browser and research tools.
- More robust memory management.
- Additional platform validation and documentation.

## Contributing

Bug reports and focused feature proposals are welcome. Please open an issue before starting a large change.

## License

No license has been added yet. Reuse and redistribution permissions should not be assumed until a license is selected and committed.

---

<p align="center"><sub>NOTX — Objective-driven AI, under operator control.</sub></p>
