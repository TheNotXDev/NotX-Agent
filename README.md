# NotX Agent

![NotX Agent — You Set the Goal. I'll Find My Path.](assets/notx-readme-banner.svg)

> [!WARNING]
> **UNDER CONSTRUCTION — ACTIVE DEVELOPMENT**
>
> NotX Agent is still being built. It is an early-stage project and is **not yet a complete, production-ready autonomous agent**. Features, commands, APIs, installation steps, and platform support may change. Some planned capabilities are not implemented yet. Check this README and the repository's issues/releases before relying on any feature.

<p align="center">
  <strong>You Set the Goal. I'll Find My Path.</strong><br/>
  An objective-driven AI agent foundation with a local CLI, configurable model providers, operator-managed notes, and explicit local controls.
</p>

---

## Project status

NotX Agent is an independent Python-based AI agent project focused on objective-oriented workflows, local operation, configurable model providers, and explicit operator control.

Development is ongoing. The current repository contains a working foundation, but it does **not** yet deliver the complete autonomous experience envisioned for the project.

### What is implemented today

- Interactive command-line chat with configured model providers.
- Provider adapters for supported hosted and local APIs.
- First-run setup, status, and local diagnostics commands.
- Locally stored operator notes that can be included as reference context.
- Standard, Custom, and Full System access-profile settings.
- A separately invoked terminal command interface with authorization checks and interactive confirmation.
- A bearer-token authenticated HTTP chat gateway bound to loopback addresses.
- Persistent emergency-stop state checked by chat/API handling and the terminal runner.
- Documentation and automated test workflow.

### Important limitations

Please read these limitations before using the project:

- Model responses **cannot automatically invoke registered tools**. There is no enabled autonomous tool-execution loop in the current implementation.
- The tool registry is an extension point; it should not be interpreted as proof that autonomous tool execution is available.
- Terminal commands are a separate operator action. NotX does not silently execute commands from model output.
- The terminal interface runs an explicitly supplied command without invoking a shell and requires authorization and confirmation.
- The Full System profile is an application setting. It does not grant root/administrator access, bypass OS permissions, or elevate privileges.
- Conversation history is currently bounded to the active interactive CLI session and bounded API request context; this is not a claim of complete persistent conversation storage.
- The HTTP gateway is restricted to loopback addresses. Remote hosting, TLS termination, remote authentication, and production deployment hardening are not included.
- The diagnostics command checks local environment/configuration state; it does not establish that a remote provider is reachable or that a model request will succeed.
- Runtime behavior and platform compatibility depend on the host environment and configured provider.

The sections below describe the current repository. Where a capability is not implemented, it is not presented as available.

---

## Table of contents

- [Requirements](#requirements)
- [Installation](#installation)
- [Quick start](#quick-start)
- [Model providers](#model-providers)
- [Access profiles and terminal permissions](#access-profiles-and-terminal-permissions)
- [Local notes](#local-notes)
- [Local HTTP API gateway](#local-http-api-gateway)
- [Emergency stop](#emergency-stop)
- [Configuration and data](#configuration-and-data)
- [CLI reference](#cli-reference)
- [Security](#security)
- [Development and tests](#development-and-tests)
- [Platform notes](#platform-notes)
- [Documentation](#documentation)
- [Contributing](#contributing)
- [License](#license)

## Requirements

- Python 3.11 or newer
- Git
- An API key for a supported hosted provider, or a reachable local OpenAI-compatible endpoint

The default local provider endpoint is http://127.0.0.1:8080/v1. You can provide a different endpoint during provider configuration.

Provider access, model availability, rate limits, and billing are controlled by the provider. Hosted API usage may require a separate API key and billing account. A consumer chat subscription does not automatically include API access.

## Installation

Clone the repository:

~~~bash
git clone https://github.com/TheNotXDev/NotX-Agent.git
cd NotX-Agent
~~~

Create and activate a virtual environment.

**Linux / macOS:**

~~~bash
python3 -m venv .venv
source .venv/bin/activate
~~~

**Windows PowerShell:**

~~~powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
~~~

Install NotX and its development dependencies:

~~~bash
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
~~~

If PowerShell blocks virtual-environment activation, review your local PowerShell execution policy rather than running commands from an unknown source. You can also invoke the environment's Python executable directly.

For Android, use the dedicated [Termux setup guide](docs/TERMUX.md). Platform-specific behavior is still being tested; do not assume every feature works identically on every operating system.

## Quick start

Run the setup wizard:

~~~bash
notx setup
~~~

Inspect local configuration and environment diagnostics:

~~~bash
notx status
notx doctor
~~~

Configure a provider. Replace the example model identifier with one supported by your provider:

~~~bash
notx model --provider openai --name YOUR_MODEL_NAME
~~~

Start an interactive chat:

~~~bash
notx chat
~~~

Inside chat:

- Type /exit to leave the session.
- Type /clear to clear the current session's conversation history.

Hosted-provider API keys are requested through hidden terminal input. Do not put credentials in command-line arguments, source files, screenshots, public issues, or commits.

## Model providers

The current CLI accepts these provider identifiers:

| Identifier | API format / behavior |
|---|---|
| openai | OpenAI Chat Completions API |
| anthropic | Anthropic Messages API |
| xai | OpenAI-compatible Chat Completions API |
| custom | Custom OpenAI-compatible endpoint; base URL required |
| local | Local OpenAI-compatible endpoint; defaults to http://127.0.0.1:8080/v1 |

Configure a provider with:

~~~bash
notx model --provider PROVIDER_ID --name MODEL_ID
~~~

The exact model identifier and API availability depend on the provider. See [Provider configuration](docs/PROVIDERS.md) for details.

## Access profiles and terminal permissions

Show the current access configuration:

~~~bash
notx acc
~~~

Select an access profile:

~~~bash
notx acc standard
notx acc custom
notx acc full
~~~

| Profile | Current behavior |
|---|---|
| **Standard** | Terminal tool access is disabled. |
| **Custom** | Terminal access is disabled unless the operator explicitly adds it to the allow-list. |
| **Full System** | Enables the terminal command interface on supported platforms; it neither enables Windows terminal execution nor elevates OS privileges. |

In Custom mode, allow or revoke terminal access:

~~~bash
notx acc custom
notx acc --allow-tool terminal
notx acc --revoke-tool terminal
~~~

Run an explicitly supplied command only after reviewing the confirmation prompt:

~~~bash
notx terminal -- pwd
~~~

NotX passes the command as an argument list rather than through a shell. Terminal execution is disabled on Windows until Emergency Stop can reliably contain and stop child processes. Review every command and its effects before confirming it. Do not enable access profiles or tools unless you understand the permissions they allow.

## Local notes

NotX provides operator-managed local text notes:

~~~bash
notx memory add "A note to keep for future chat context"
notx memory list
notx memory search "future chat"
notx memory delete 1
notx memory clear
~~~

Deletion and clearing require confirmation. Notes are stored locally in the NotX data directory. When memory is enabled and the selected provider is the loopback-only Local provider, up to 12 recent notes can be included as reference context. Cloud and custom providers do not receive saved notes. Use a numeric loopback IP for the Local provider (for example, 127.0.0.1 or [::1]). Changing providers resets CLI-managed chat history.

This is a notes feature. It does not mean the model trains itself, autonomously learns, or automatically creates new skills.

## Local HTTP API gateway

Start the gateway:

~~~bash
notx gateway
~~~

The default bind address is 127.0.0.1 and the default port is 8765. The gateway creates or reuses a bearer token in the local configuration without printing it. To read the existing token, use `notx gateway --show-token` in a second private interactive terminal. This command exits without starting a server and refuses pipes or redirection. Do not run it while recording or sharing your screen.

Current endpoints:

| Method | Path | Purpose |
|---|---|---|
| GET | /health | Local health response |
| POST | /v1/chat/completions | Authenticated chat request |

Example request (replace the token and message):

~~~bash
curl http://127.0.0.1:8765/v1/chat/completions \
  -H "Authorization: Bearer YOUR_LOCAL_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"messages":[{"role":"user","content":"Hello, NotX."}]}'
~~~

The gateway accepts a bounded messages array and forwards conversation context to the configured provider. Non-loopback bind addresses are rejected. The gateway is not designed for direct public-internet exposure.

## Emergency stop

Enable the emergency stop:

~~~bash
notx stop
~~~

Check the current state:

~~~bash
notx status
~~~

Resume requires two separate confirmations:

~~~bash
notx resume
~~~

The stop marker is checked by chat/API request handling and by the terminal command runner. It is not a system-wide process manager and does not stop unrelated processes.

## Configuration and data

By default, NotX stores local data under:

~~~text
~/.notx/
├── config.json
├── memory.json
└── STOP
~~~

Set NOTX_HOME before launching NotX to use a different data directory.

Keep this directory private. It may contain provider credentials, a gateway bearer token, and saved notes. The repository includes [.env.example](.env.example) as a reference for optional configuration variable names. Never commit real credentials.

## CLI reference

| Command | Description |
|---|---|
| notx --help | Show CLI help |
| notx setup | Run first-time setup |
| notx status | Show safe local status; API keys are not printed |
| notx doctor | Run local environment and configuration diagnostics |
| notx chat | Start interactive chat |
| notx model | Show provider settings |
| notx model --provider NAME --name MODEL | Configure a provider |
| notx acc | Show the access profile and allowed tools |
| notx acc MODE | Change profile: standard, custom, or full |
| notx memory add TEXT | Save a local note |
| notx memory list | List local notes |
| notx memory search TEXT | Search local notes |
| notx memory delete NUMBER | Delete one note after confirmation |
| notx memory clear | Delete all notes after confirmation |
| notx tools | List registered tools |
| notx terminal -- COMMAND | Run one confirmed command if terminal access is authorized |
| notx gateway | Start the localhost API gateway without printing its token |
| notx gateway --show-token | Display the existing token in a private interactive terminal and exit |
| notx stop | Enable the emergency stop |
| notx resume | Resume after two confirmations |
| notx update | Print source update instructions |

This reference reflects the current CLI implementation. Run notx --help in your installed version for the commands and options available in that checkout.

## Security

NotX is under active development. Treat it as software that requires review before use, especially when enabling terminal access or configuring provider credentials.

Current safeguards include:

- Provider API keys are not printed by the status command.
- Configuration and notes are stored outside the repository; file permissions are restricted where the platform supports it.
- Provider redirects are rejected, response sizes are bounded, and provider errors avoid displaying response bodies.
- Provider URLs containing embedded credentials are rejected.
- Plain HTTP provider URLs are accepted only for loopback hosts.
- Terminal commands require authorization and interactive confirmation and are not executed through a shell.
- The gateway is restricted to loopback addresses and requires a bearer token for chat requests.
- Emergency-stop state is checked by chat/API request handling and the terminal runner.

Do not run NotX as root or administrator unless a specific task genuinely requires elevated permissions. Never expose the local gateway or share its bearer token.

Read [Security model](docs/SECURITY.md) for implementation details and known limitations.

## Development and tests

Clone the repository and install the development dependencies:

~~~bash
python -m pip install -e ".[dev]"
~~~

Run compilation and tests:

~~~bash
python -m compileall -q src
pytest -q
~~~

The GitHub Actions workflow in [.github/workflows/tests.yml](.github/workflows/tests.yml) is configured to run compilation and pytest on Ubuntu with Python 3.11, 3.12, 3.13, and 3.14. This describes the configured workflow, not the status of the latest run. Check the repository's **Actions** tab for current results.

## Platform notes

- **Linux:** Follow the standard virtual-environment installation above.
- **macOS:** Follow the standard virtual-environment installation above; platform-specific behavior should be verified on the target machine.
- **Windows:** Use the PowerShell virtual-environment activation instructions above. Windows compatibility testing is ongoing.
- **Android / Termux:** Follow [docs/TERMUX.md](docs/TERMUX.md). Termux compatibility testing is ongoing.

Installation instructions are provided as a starting point. They are not a claim that every platform has completed compatibility certification.

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Provider configuration](docs/PROVIDERS.md)
- [Security model](docs/SECURITY.md)
- [Android Termux setup](docs/TERMUX.md)

## Contributing

NotX Agent is under active development. Bug reports, reproducible test cases, documentation improvements, and focused feature proposals are welcome.

Before making a substantial change:

1. Check existing issues and pull requests.
2. Open an issue to discuss the problem and proposed approach.
3. Keep changes focused and include tests where practical.
4. Do not include API keys, personal data, local configuration, or other secrets in commits or issue reports.

Contributions are subject to review and may be revised before merging.

## License

**No license file is currently present in this repository.** Until a license is added, do not assume that reuse, modification, or redistribution of this project's code is permitted.

---

<p align="center">
  <strong>NotX Agent</strong><br/>
  <sub>You Set the Goal. I'll Find My Path.</sub>
</p>
