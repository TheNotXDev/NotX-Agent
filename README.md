# NotX Agent

![NotX Agent — You Set the Goal. I’ll Find My Path.](assets/notx-readme-banner.webp)

<p align="center">
  <strong>You Set the Goal. I'll Find My Path.</strong>
</p>

<p align="center">
  An objective-driven AI agent project with a local command-line interface, configurable model providers, operator-managed notes, and explicit local controls.
</p>

---

## Overview

NotX Agent is a Python-based AI agent foundation. The current implementation provides an interactive chat CLI, connections to supported hosted or local model APIs, locally stored operator notes, access-profile settings, an authenticated localhost HTTP gateway, and a separately invoked terminal command interface.

NotX currently sends chat requests to the configured model provider and displays the returned text. It does **not** let model responses automatically invoke registered tools. Terminal commands are a separate operator action and require authorization and confirmation.

## Current implementation

The repository currently includes:

- **Command-line interface:** first-run setup, status, diagnostics, chat, provider configuration, access settings, notes, gateway, emergency stop, and resume commands.
- **Model-provider adapters:** OpenAI Chat Completions-compatible providers, xAI, custom OpenAI-compatible endpoints, local OpenAI-compatible endpoints, and the Anthropic Messages API.
- **Conversation context:** bounded chat history during an interactive CLI session and bounded history forwarding through the local API.
- **Local notes:** operator-saved text notes with list, search, delete, and clear operations. When enabled, recent notes are added to the model prompt as reference context.
- **Access settings:** Standard, Custom, and Full System profiles, plus a per-tool allow-list for Custom mode.
- **Confirmed terminal interface:** runs one explicitly supplied command without invoking a shell, after access checks and interactive confirmation.
- **Local API gateway:** bearer-token authenticated chat endpoint bound to loopback addresses only.
- **Emergency stop:** persistent stop state that blocks new chat/API requests and is checked by the terminal runner.
- **Local diagnostics:** checks the Python version, platform information, configuration directory, provider configuration state, and emergency-stop state.

These describe the code currently present in this repository; they are not claims of unattended or continuous operation.

## Important limitations

The current implementation is an early foundation, not a fully autonomous desktop or system operator.

- Model output cannot automatically call tools.
- The tool registry is an extension point; no built-in autonomous tool-execution loop is enabled.
- The terminal interface does not provide unrestricted shell access. It runs a supplied command as a separate process, without a shell, and requires explicit confirmation.
- The Full System profile is an application setting. It does not grant root access, bypass operating-system permissions, or elevate privileges.
- The HTTP gateway is localhost-only. Remote hosting, TLS termination, remote authentication, and deployment hardening are not included.
- The diagnostics command does not make a network request to verify provider availability.
- Availability and runtime behavior depend on the host environment and the configured provider.

## Requirements

- Python 3.11 or newer
- Git
- An API key for a hosted provider, or a reachable local OpenAI-compatible endpoint

The local provider defaults to `http://127.0.0.1:8080/v1`. A different endpoint can be supplied during provider configuration.

## Installation

```sh
git clone https://github.com/TheNotXDev/NotX-Agent.git
cd NotX-Agent

python -m venv .venv
source .venv/bin/activate

python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

On Windows PowerShell, activate the virtual environment with:

```powershell
.venv\Scripts\Activate.ps1
```

For Android Termux-specific setup instructions, see [docs/TERMUX.md](docs/TERMUX.md).

## Quick start

Run the setup wizard:

```sh
notx setup
```

Check the local configuration:

```sh
notx status
notx doctor
```

Configure a provider (replace the model name with one accepted by your provider):

```sh
notx model --provider openai --name YOUR_MODEL_NAME
```

The CLI requests hosted-provider API keys through hidden terminal input. Do not put API keys in command-line arguments, source files, screenshots, or public issue reports.

Start an interactive chat:

```sh
notx chat
```

Type `/exit` to leave the chat or `/clear` to clear the current session's conversation history.

## Supported provider identifiers

The current CLI accepts these provider identifiers:

| Identifier | API format / default |
|---|---|
| `openai` | OpenAI Chat Completions API |
| `anthropic` | Anthropic Messages API |
| `xai` | OpenAI-compatible Chat Completions API |
| `custom` | Custom OpenAI-compatible endpoint; base URL required |
| `local` | Local OpenAI-compatible endpoint; defaults to `http://127.0.0.1:8080/v1` |

Provider model identifiers, API availability, and billing are controlled by the provider. Hosted API usage may require a separate API key and billing account; a ChatGPT subscription does not automatically include API usage.

See [docs/PROVIDERS.md](docs/PROVIDERS.md) for configuration details.

## Access profiles and terminal permissions

View the current access profile:

```sh
notx acc
```

Select a profile:

```sh
notx acc standard
notx acc custom
notx acc full
```

- **Standard** — terminal tool access is disabled.
- **Custom** — terminal access is disabled unless the operator explicitly adds it to the allow-list.
- **Full System** — enables the terminal command interface within NotX. It does not bypass operating-system permissions or provide automatic privilege escalation.

Allow or revoke terminal access in Custom mode:

```sh
notx acc custom
notx acc --allow-tool terminal
notx acc --revoke-tool terminal
```

Run a command only when authorized and after reviewing the confirmation prompt:

```sh
notx terminal -- pwd
```

NotX passes the command as an argument list rather than through a shell. Review every command before confirming it.

## Local notes

NotX supports operator-managed local text notes:

```sh
notx memory add "A note to keep for future chat context"
notx memory list
notx memory search "future chat"
notx memory delete 1
notx memory clear
```

Deletion and clearing ask for confirmation. Notes are stored locally in the NotX data directory. When memory is enabled, up to the 12 most recent notes are included in the model prompt as reference context. This is a notes feature; it does not mean the model trains itself or automatically learns new skills.

## Local HTTP API

Start the gateway:

```sh
notx gateway
```

The default bind address is `127.0.0.1` and the default port is `8765`. The gateway creates or reuses a bearer token in the local configuration and prints it at startup. Keep this token private.

Endpoints:

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | Local health response |
| `POST` | `/v1/chat/completions` | Authenticated chat request |

Example request (replace the token and message):

```sh
curl http://127.0.0.1:8765/v1/chat/completions \
  -H "Authorization: Bearer YOUR_LOCAL_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"messages":[{"role":"user","content":"Hello, NotX."}]}'
```

The gateway accepts a bounded `messages` array and forwards the conversation context to the configured provider. It rejects non-loopback bind addresses. It is not designed for direct public-internet exposure.

## Emergency stop

Stop new NotX chat/API requests:

```sh
notx stop
```

Check the state:

```sh
notx status
```

Resume requires two separate confirmations:

```sh
notx resume
```

The stop marker is checked by chat/API request handling and by the terminal command runner. It is not a system-wide process manager and does not stop unrelated processes.

## Configuration and data

By default, NotX stores its local data under:

```text
~/.notx/
├── config.json
├── memory.json
└── STOP
```

Set `NOTX_HOME` before launching NotX to use a different data directory. Keep this directory private: it can contain provider credentials, a gateway bearer token, and saved notes.

The repository includes [.env.example](.env.example) as a list of optional configuration variable names. Do not commit real credentials.

## CLI command reference

| Command | Description |
|---|---|
| `notx --help` | Show CLI help |
| `notx setup` | Run first-time setup |
| `notx status` | Show safe local status; API keys are not printed |
| `notx doctor` | Run local environment and configuration diagnostics |
| `notx chat` | Start interactive chat |
| `notx model` | Show provider settings |
| `notx model --provider NAME --name MODEL` | Configure a provider |
| `notx acc` | Show the access profile and allowed tools |
| `notx acc MODE` (MODE: `standard`, `custom`, or `full`) | Change the access profile |
| `notx memory add TEXT` | Save a local note |
| `notx memory list` | List local notes |
| `notx memory search TEXT` | Search local notes |
| `notx memory delete NUMBER` | Delete one note after confirmation |
| `notx memory clear` | Delete all notes after confirmation |
| `notx tools` | List registered tools |
| `notx terminal -- COMMAND` | Run one confirmed command if terminal access is authorized |
| `notx gateway` | Start the localhost API gateway |
| `notx stop` | Enable the emergency stop |
| `notx resume` | Resume after two confirmations |
| `notx update` | Print source update instructions |

## Security notes

- Keep provider API keys and the gateway token private.
- Configuration and notes are stored outside the repository; file permissions are restricted where the platform supports it.
- Provider redirects are rejected, provider response sizes are bounded, and provider errors avoid displaying response bodies.
- Provider URLs containing embedded credentials are rejected. Plain HTTP provider URLs are accepted only for loopback hosts.
- Terminal commands require authorization and interactive confirmation and are not executed through a shell.
- The gateway is restricted to loopback addresses and requires a bearer token for chat requests.
- Do not run NotX as root unless a specific task genuinely requires it.

Read [docs/SECURITY.md](docs/SECURITY.md) for the current security model and its limitations. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for module responsibilities and request flow.

## Development and tests

Install the development dependency:

```sh
python -m pip install -e ".[dev]"
```

Run compilation and tests:

```sh
python -m compileall -q src
pytest -q
```

The GitHub Actions workflow in [.github/workflows/tests.yml](.github/workflows/tests.yml) is configured to run compilation and pytest on Ubuntu with Python 3.11, 3.12, 3.13, and 3.14. This README describes the configured workflow; check the Actions tab for the latest run results.

## Project documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Provider configuration](docs/PROVIDERS.md)
- [Security model](docs/SECURITY.md)
- [Android Termux setup](docs/TERMUX.md)

## Contributing

Bug reports and focused feature proposals are welcome. For a substantial change, open an issue before beginning implementation.

## License

No license file is currently present in this repository. Until a license is added, do not assume that reuse, modification, or redistribution is permitted.

---

<p align="center">
  <sub>NotX Agent · You Set the Goal. I'll Find My Path.</sub>
</p>
