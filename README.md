# NOTX

![NotX Agent](assets/notx-readme-banner.svg)

<p align="center">
  <strong>I don't just process commands.</strong><br>
  <strong>I understand objectives.</strong><br>
  <strong>I plan. I adapt. I execute.</strong>
</p>

<p align="center"><em>A general-purpose AI agent designed to run in your own environment.</em></p>

---

## What is NotX Agent?

**NotX Agent** is an objective-oriented AI agent project built around a local command-line runtime and a shared agent core. It is designed to run in an environment controlled by its operator: a Windows PC, Linux machine, laptop, VPS, or Android device through Termux.

The current build provides:

- A Python CLI with first-run setup and local diagnostics.
- A persistent foreground chat session.
- Configurable hosted and local AI provider connections.
- Local operator-saved notes and conversation context.
- Standard, Custom, and Full System access-profile preferences.
- An explicitly confirmed terminal command runner.
- A persistent emergency stop and confirmed resume flow.
- An authenticated localhost HTTP API.
- An optional allowlisted Discord chat interface.
- An optional allowlisted Telegram chat interface.
- A permission-gated ADB mobile-control foundation.
- An editable `SOUL.md` identity profile.
- A local `SKILL.md` discovery and installation foundation.
- A bounded objective tool loop with workspace file operations, environment inspection, allowlisted dependency installation, local/GitHub skill installation, and permission-gated ADB device discovery/info/tap actions.
- Configurable routine-action approval mode, with explicit approval always required for high-risk actions. Always Approval never disables high-risk confirmation.
- Automated tests and a GitHub Actions test workflow.

NotX is still an evolving project. Its current terminal agent can use a bounded tool loop for workspace files, environment inspection, allowlisted dependency installation, SKILL.md management, and permission-gated ADB actions. Host installs and skill downloads require approval in the default mode; terminal commands and Android interaction always require explicit high-risk approval. Discord and Telegram are allowlisted chat-only interfaces. Browser automation, unrestricted device automation, and remote approval workflows are not implemented. Those capabilities must not be assumed to exist just because they are part of the longer-term direction.

## Contents

- [Requirements](#requirements)
- [Environment detection and dependency installation](#environment-detection-and-dependency-installation)
- [Installation](#installation)
  - [1. Windows](#1-windows)
  - [2. Android with Termux](#2-android-with-termux)
  - [3. Linux](#3-linux)
- [First-time setup](#first-time-setup)
- [Configure an AI provider](#configure-an-ai-provider)
- [Start NotX](#start-notx)
- [CLI command reference](#cli-command-reference)
- [Access profiles and terminal permissions](#access-profiles-and-terminal-permissions)
- [Memory](#memory)
- [SOUL.md identity](#soulmd-identity)
- [Approval policy](#approval-policy)
- [Local skills](#local-skills)
- [Android mobile control (ADB)](#android-mobile-control-adb)
- [Discord interface](#discord-interface)
- [Telegram interface](#telegram-interface)
- [Local API gateway](#local-api-gateway)
- [Emergency stop and resume](#emergency-stop-and-resume)
- [Configuration and data locations](#configuration-and-data-locations)
- [Security model and current limitations](#security-model-and-current-limitations)
- [Development and tests](#development-and-tests)
- [Roadmap](#roadmap)
- [Troubleshooting](#troubleshooting)
- [License](#license)

## Requirements

- Python **3.11 or newer**.
- Git.
- Internet access to clone the repository and install Python packages.
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:a7400f170a78bc492eaff5786fcf7712eda72836946561fe5a0f69a6685ab070 -->

- The public repository can be cloned over HTTPS without signing in.

<!-- /coderabbit-ai-generated:v1 -->
- An API key from a supported hosted provider, or a running local OpenAI-compatible inference server.

Optional:
- GitHub CLI (`gh`) makes private-repository authentication and cloning easier.
- Discord interface: a Discord bot application and the optional `discord.py` dependency.
- Telegram interface: a Telegram bot token and the optional `python-telegram-bot` dependency.

> **Important:** A ChatGPT subscription does not include API credits for OpenAI or other hosted providers. Provider API usage and billing are separate.

---

# Installation

Choose the instructions for your operating system. Follow the commands in order. Commands below assume a fresh installation unless stated otherwise.

## 1. Windows

These instructions use **PowerShell**.

### Step 1 — Install Python and Git

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:31a89a6288b027710654db3675d3369aff7b5b2a78e57e3dd3a0a9cd02a836ef -->

Install Python 3.11 or newer and Git for Windows. Without winget, use the Windows installers from [Python](https://www.python.org/downloads/windows/) and [Git](https://git-scm.com/downloads/win), reopen PowerShell, and check the versions below. Install optional tools manually from their publishers, run `notx env --verify`, and use Windows Installed apps or their original package manager for removal. NotX does not uninstall host packages or download models.

<!-- /coderabbit-ai-generated:v1 -->

If Windows Package Manager (`winget`) is available, open PowerShell and run:

```powershell
winget install --id Python.Python.3.12 -e
winget install --id Git.Git -e
```

Install GitHub CLI as well (recommended for private repository access):

```powershell
winget install --id GitHub.cli -e
```

Close and reopen PowerShell after installation. Check that the commands are available:

```powershell
py --version
git --version
gh --version
```

Python must report version 3.11 or newer. If `py` is unavailable, try `python --version` and use `python` instead of `py` in the remaining commands.

### Step 2 — Sign in to GitHub

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:8c9c42525f433fcbea3aa5d26c07419dc5b76c04fe74b424c791b9d6b418b313 -->

GitHub sign-in is optional for cloning. To authenticate for development:

<!-- /coderabbit-ai-generated:v1 -->

```powershell
gh auth login
```

Follow the prompts and complete browser authentication. Verify the account:

```powershell
gh auth status
```

### Step 3 — Clone the repository

```powershell
cd $HOME
gh repo clone TheNotXDev/NotX-Agent
cd NotX-Agent
```

If you already have the repository cloned, go into its folder instead of cloning it again.

### Step 4 — Create and activate a virtual environment

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation because of the execution policy, allow script activation for the current PowerShell process only, then activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

This change applies only to the current PowerShell process. It does not permanently change the system execution policy.

### Step 5 — Install NotX

```powershell
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

Optional Discord support:

```powershell
python -m pip install -e ".[discord]"
```

### Step 6 — Verify the installation

```powershell
notx --help
notx status
notx doctor
python -m compileall -q src
pytest -q
```

If PowerShell says that `notx` is not recognized, confirm that the virtual environment is active. Activate it again from the repository directory:

```powershell
.\.venv\Scripts\Activate.ps1
```

### Step 7 — Configure and launch NotX

```powershell
notx setup
notx model --provider openai --name YOUR_MODEL_NAME
notx run
```

Replace `YOUR_MODEL_NAME` with the exact model identifier supplied by your provider. The provider command prompts for the API key using hidden input; the key is not passed as a command-line argument.

To leave the interactive session, enter `/exit`.

---

## 2. Android with Termux

Use the current Termux app from a trusted source such as F-Droid or the official Termux GitHub releases. Avoid mixing Termux and plugin apps installed from different sources because Android signature mismatches can prevent them from working together.

### Step 1 — Install Termux

Install and open Termux. Grant Android permissions only when a feature genuinely requires them. Basic NotX CLI usage does not require root access.

### Step 2 — Update Termux packages

```sh
pkg update && pkg upgrade -y
```

### Step 3 — Install prerequisites

```sh
pkg install -y python git gh
```

Check the installed versions:

```sh
python --version
git --version
gh --version
```

Python must be version 3.11 or newer.

### Step 4 — Authenticate with GitHub

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:c83374dae727d998622447684789ba88428564e6f67dc17049dfdfbd3caed800 -->

Sign-in is optional for public HTTPS clones. To use an authenticated GitHub CLI session:

<!-- /coderabbit-ai-generated:v1 -->

```sh
gh auth login
```

Follow the prompts. Check the authentication status:

```sh
gh auth status
```

### Step 5 — Clone the repository

```sh
cd ~
gh repo clone TheNotXDev/NotX-Agent
cd NotX-Agent
```

If you already cloned the repository, simply move into its directory:

```sh
cd ~/NotX-Agent
```

### Step 6 — Create and activate a virtual environment

```sh
python -m venv .venv
source .venv/bin/activate
```

When the environment is active, your shell prompt will usually show `.venv`.

### Step 7 — Install NotX

```sh
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

Optional Discord support:

```sh
python -m pip install -e ".[discord]"
```

### Step 8 — Verify the installation

```sh
notx --help
notx status
notx doctor
python -m compileall -q src
pytest -q
```

### Step 9 — Configure and launch NotX

```sh
notx setup
notx model --provider openai --name YOUR_MODEL_NAME
notx run
```

Replace `YOUR_MODEL_NAME` with the model identifier from your provider. NotX will prompt for the API key using hidden input.

To exit the interactive chat, type `/exit`.

### Termux notes

- Keep Termux open while using the foreground NotX session.
- Android may stop background processes because of battery optimization or memory pressure. A foreground terminal session is not a 24/7 service manager.
- Do not run NotX as root. The Full System profile does not bypass Android's app sandbox or grant device-control permissions.
- Limited ADB foundations are available for authorized-device discovery, basic device information, and explicitly approved taps, restricted text entry, and allowlisted key events when ADB is configured. Full app workflows, screenshots, accessibility inspection, and unrestricted phone automation are not implemented.
- Test platform-specific behavior on the actual Android device; passing Linux CI tests does not prove Termux compatibility.

---

## 3. Linux

The following commands use **Ubuntu or Debian**. On another distribution, install the equivalent Python 3.11+, Python venv/pip, Git, and GitHub CLI packages with that distribution's package manager.

### Step 1 — Install system prerequisites

```sh
sudo apt update
sudo apt install -y git python3 python3-venv python3-pip
```

Check Python:

```sh
python3 --version
git --version
```

Python must be version 3.11 or newer. If your distribution provides an older Python version, install a supported version before continuing.

Install GitHub CLI if you want to use it for private repository authentication. Follow the official installation instructions for your Linux distribution: https://github.com/cli/cli/blob/trunk/docs/install_linux.md

### Step 2 — Authenticate with GitHub

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:b03e9098b4a1de61985daf89d6f6767ec88b4b72e0b2fdcf4e61f1ade8af8dcc -->

Public HTTPS clones do not require authentication. To sign in with the optional GitHub CLI:

<!-- /coderabbit-ai-generated:v1 -->

```sh
gh auth login
gh auth status
```

Complete the login flow with an account that has access to the repository.

### Step 3 — Clone the repository

```sh
cd ~
gh repo clone TheNotXDev/NotX-Agent
cd NotX-Agent
```

If you use Git over HTTPS or SSH without GitHub CLI, authenticate Git first, then clone:

```sh
git clone https://github.com/TheNotXDev/NotX-Agent.git
cd NotX-Agent
```

### Step 4 — Create and activate a virtual environment

```sh
python3 -m venv .venv
source .venv/bin/activate
```

### Step 5 — Install NotX

```sh
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

Optional Discord support:

```sh
python -m pip install -e ".[discord]"
```

### Step 6 — Verify the installation

```sh
notx --help
notx status
notx doctor
python -m compileall -q src
pytest -q
```

### Step 7 — Configure and launch NotX

```sh
notx setup
notx model --provider openai --name YOUR_MODEL_NAME
notx run
```

Replace `YOUR_MODEL_NAME` with the exact model identifier from your provider. The API key is requested through hidden input.

To exit the interactive chat, type `/exit`.

---

## Environment detection and dependency installation

Inspect the host before installing anything:

```sh
notx env
notx doctor
```

The current allowlist is `git`, `python`, `adb`, `curl`, and `ffmpeg`. Install one supported dependency with:

```sh
notx install git
notx install adb
```

NotX detects Termux, APT, DNF, Pacman, Homebrew, or Windows winget where available. It uses fixed package mappings and argument arrays, not shell command strings. The default approval mode asks before installation; Always Approval can skip routine package prompts after the operator explicitly enables it. NotX will not invoke `sudo` or silently elevate privileges. Some packages/platform combinations are intentionally unsupported and must be installed by the operator.

## First-time setup

The setup wizard saves your local access preference and can optionally configure an AI provider:

```sh
notx setup
```

During setup:

1. Choose an access profile: `standard`, `custom`, or `full`.
2. Confirm Full System mode if you select it.
3. Optionally choose an AI provider.
4. Enter the model identifier and provider endpoint when requested.
5. Enter the API key through the hidden prompt for hosted providers.
6. NotX saves the configuration in its local data directory.

You can inspect the current configuration summary without revealing API keys:

```sh
notx status
notx doctor
notx acc
notx model
```

## Configure an AI provider

NotX currently supports these provider identifiers:

| Provider | Description |
|---|---|
| `openai` | OpenAI API |
| `anthropic` | Anthropic Messages API |
| `xai` | xAI API |
| `custom` | A custom OpenAI-compatible endpoint |
| `local` | A local OpenAI-compatible inference server |

Examples:

**OpenAI**

```sh
notx model --provider openai --name MODEL_NAME
```

**Anthropic**

```sh
notx model --provider anthropic --name MODEL_NAME
```

**xAI**

```sh
notx model --provider xai --name MODEL_NAME
```

**Custom OpenAI-compatible endpoint**

```sh
notx model --provider custom --name MODEL_NAME --base-url https://YOUR-ENDPOINT/v1
```

**Local OpenAI-compatible endpoint**

The default local endpoint is `http://127.0.0.1:8080/v1`:

```sh
notx model --provider local --name MODEL_NAME
```

For a different local server address:

```sh
notx model --provider local --name MODEL_NAME --base-url http://127.0.0.1:PORT/v1
```

Use the exact model name and endpoint format supplied by your provider or local inference server. Hosted provider usage may be billed separately. Never paste API keys into source code, shell commands, screenshots, or public issue reports.

More details: [Provider configuration](docs/PROVIDERS.md).

## Start NotX

Start the persistent interactive terminal chat:

```sh
notx run
```

Aliases:

```sh
notx start
notx chat
```

Inside the session:

- Enter a message to chat with the configured model.
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:b213c3734e8d2e7eee6fc7d8eb53a640a750e4c54a400d77e9090bc5abfcf9f8 -->

- Type `/clear` to start a new conversation in the same project. The previous conversation remains on disk.

<!-- /coderabbit-ai-generated:v1 -->
- Type `/exit` to close the session.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:9555b6ddd8b6639c919bf0198a567f18906431a8bc1a5011d85566abcfe5c3cb -->

Reopen with `notx run --project PROJECT --conversation ID`. Use `notx-conversations list --project PROJECT` to find the ID. To store a file locally, run `notx-conversations attach ID FILE`; list with `notx-conversations attachments ID` and export with `notx-conversations export-attachment ID ATTACHMENT_ID NEW_PATH`. Files are limited to 8 MiB each, kept out of model history, included in database backups, and removed from the active database when their conversation is deleted. Existing backups keep their copies.

This is a foreground session. See [provider profiles](docs/PROVIDERS.md) for local switching and the [verification tracker](docs/WORKSTREAM_B_PROGRESS.md) for platform evidence.

<!-- /coderabbit-ai-generated:v1 -->

## CLI command reference

| Command | What it does |
|---|---|
| `notx --help` | Show available commands and help |
| `notx setup` | Run first-time setup |
| `notx status` | Show safe local status, including approval mode, without printing API keys |
| `notx doctor` | Check the local environment and configuration |
| `notx env` | Detect OS, package manager, and common tools |
| `notx install TOOL` | Install an allowlisted dependency after approval |
| `notx acc` | Show the current access profile |
| `notx acc standard` | Select Standard access |
| `notx acc custom` | Select Custom access |
| `notx acc full` | Select Full System preference |
| `notx acc --allow-tool terminal` | Allow the terminal tool in Custom mode |
| `notx acc --allow-tool mobile` | Allow ADB mobile controls in Custom mode |
| `notx acc --revoke-tool terminal` | Revoke terminal permission in Custom mode |
| `notx model` | Show provider settings |
| `notx model --provider NAME --name MODEL` | Configure a provider |
| `notx run` | Start the persistent terminal chat |
| `notx discord --configure` | Configure the optional Discord interface |
| `notx discord` | Start the Discord chat interface |
| `notx telegram --configure` | Configure the optional Telegram interface |
| `notx telegram` | Start the Telegram chat interface |
| `notx mobile devices` | List connected/authorized Android devices |
| `notx mobile info SERIAL` | Read basic Android device information |
| `notx mobile tap SERIAL X Y` | Tap screen coordinates after high-risk approval |
| `notx mobile text SERIAL TEXT` | Type restricted text after high-risk approval |
| `notx mobile key SERIAL KEY` | Send an allowlisted key event after high-risk approval |
| `notx memory list` | List saved notes |
| `notx memory add "TEXT"` | Save a note |
| `notx memory search WORDS` | Search saved notes |
| `notx memory delete NUMBER` | Delete one note after confirmation |
| `notx memory clear` | Delete all notes after confirmation |
| `notx tools` | List registered tools |
| `notx soul` | Show active SOUL.md instructions |
| `notx soul path` | Show the active SOUL.md file path |
| `notx approval` | Show current approval mode |
| `notx approval always-ask` | Require approval for routine actions |
| `notx approval always-approval` | Enable automatic approval for routine low/medium-risk actions after confirmation |
| `notx skills list` | List installed local skills |
| `notx skills inspect PATH` | Inspect a local SKILL.md file |
| `notx skills install PATH` | Install a local skill manifest after confirmation |
| `notx skills remove NAME` | Remove an installed skill after confirmation |
| `notx terminal -- COMMAND` | Run one explicitly confirmed local command |
| `notx gateway` | Start the authenticated localhost API |
| `notx stop` | Enable the persistent emergency stop |
| `notx resume` | Resume after two separate confirmations |
| `notx update` | Show source update instructions |

## Access profiles and terminal permissions

NotX provides three access-profile settings:

- **Standard** — baseline behavior. Terminal command execution is disabled.
- **Custom** — enables only tools that the operator explicitly allows.
- **Full System** — records the operator's preference for broader local access and enables the terminal command interface. It does not grant root or administrator privileges and does not override operating-system permissions.

To enable selected workspace tools in Custom mode:

```sh
notx acc custom
notx acc --allow-tool list_directory
notx acc --allow-tool read_text_file
notx acc --allow-tool write_text_file
```

To enable the separate manual terminal command runner:

```sh
notx acc --allow-tool terminal
```

To revoke it:

```sh
notx acc --revoke-tool terminal
```

To run a command:

```sh
notx terminal -- pwd
```

On Windows, use a command available in the current Windows environment, for example:

```powershell
notx terminal -- whoami
```

NotX displays the command and asks for confirmation before executing it. The terminal agent can also request terminal commands through its tool loop when the terminal permission is enabled; those requests always require the exact high-risk `Approve` confirmation. The terminal agent uses a bounded provider tool-call loop. It can list workspace directories, read UTF-8 files, create new files without overwriting, and request argv-based terminal commands. Standard mode exposes read-only workspace tools; Custom mode requires explicit grants; Full mode exposes all built-in tools. Model-requested terminal commands always require terminal permission and an explicit high-risk `Approve` response; they are never passed through a shell.

## Memory

NotX includes local operator-saved text notes. Notes can be listed, searched, added, and deleted.

```sh
notx memory add "My project is NotX Agent"
notx memory list
notx memory search NotX
notx memory delete 1
```

To clear all notes, run:

```sh
notx memory clear
```

Deletion and clearing require confirmation. Notes are stored locally and can be added to the agent's context. This is not yet an autonomous, self-organizing long-term memory system.

## SOUL.md identity

NotX loads its default identity instructions from the repository's `SOUL.md`. An operator-owned override takes precedence at `~/.notx/SOUL.md` (or `$NOTX_HOME/SOUL.md`). View the active instructions and path:

```sh
notx soul
notx soul path
```

Edit the local file with your preferred text editor. SOUL.md controls identity and working style only; it cannot grant permissions, approve actions, bypass the emergency stop, or override security controls.

## Approval policy

The default is `always_ask`: routine actions require approval. To enable automatic approval for routine low- and medium-risk actions:

```sh
notx approval always-approval
```

The CLI asks you to confirm enabling this mode. To restore the default:

```sh
notx approval always-ask
```

High- and critical-risk actions always require an explicit `Approve` response, even in Always Approval mode. In the terminal interface, unanswered approval prompts are repeated after five minutes, up to three reminders (four total attempts), then automatically cancelled. This is not yet a remote asynchronous notification service. No response is never treated as consent.

## Local skills

A skill is an instruction directory containing a `SKILL.md` file. The current foundation supports listing, inspecting, installing from a local directory, and removing installed skills:

```sh
notx skills list
notx skills inspect /path/to/my-skill
notx skills install /path/to/my-skill
notx skills install https://github.com/owner/repository --subdir path/to/skill
notx skills remove my-skill
```

Installation and removal ask for confirmation. Only the validated `SKILL.md` file is copied; skill code is not executed. Remote installation from a supplied public GitHub repository URL is supported; NotX clones without submodules and copies only the selected `SKILL.md`, without executing repository code. Search/discovery, commit pinning/signature verification, update management, and automatic skill execution are not implemented yet.

## Discord interface

The optional Discord adapter lets allowlisted Discord users chat with the same NotX agent core. It is a **chat-only interface** in the current build; it cannot execute terminal commands.

### Step 1 — Install the optional dependency

Run this from the activated NotX virtual environment:

```sh
python -m pip install -e ".[discord]"
```

### Step 2 — Create and configure a Discord bot

1. Create a bot application in the Discord Developer Portal: https://discord.com/developers/applications
2. Add a bot to the application.
3. Enable **Message Content Intent** in the bot settings.
4. Invite the bot to a server with only the permissions it needs to read and send messages.
5. Copy the bot token and keep it private.

### Step 3 — Configure NotX

```sh
notx discord --configure
```

Enter the bot token using the hidden prompt, then enter at least one trusted Discord user ID. Channel IDs are optional; leaving the channel list blank allows configured users in any channel the bot can read.

### Step 4 — Start the bot

```sh
notx discord
```

In an allowed channel, send:

```text
!notx your message
```

Keep the bot token private. Do not commit it to Git or share it in screenshots. Discord access is controlled by the configured user and channel allowlists.

## Android mobile control (ADB)

NotX includes a restricted ADB control foundation. Enable Android Developer Options and USB debugging on the phone, connect it, unlock it, and accept the device authorization prompt. NotX cannot bypass Android's authorization or app sandbox.

Grant mobile access:

```sh
notx acc custom
notx acc --allow-tool mobile
```

Or use Full System access (which still does not grant Android root):

```sh
notx acc full
```

List devices and inspect one:

```sh
notx mobile devices
notx mobile info DEVICE_SERIAL
```

Supported interactions:

```sh
notx mobile tap DEVICE_SERIAL 500 800
notx mobile text DEVICE_SERIAL hello
notx mobile key DEVICE_SERIAL HOME
```

Screen taps, text input, and key events always require high-risk `Approve` confirmation, even in Always Approval mode. Text input and key events use strict allowlists. This is not yet full phone automation: app-specific workflows, screenshots, accessibility-tree inspection, remote wireless pairing, and background device management remain future work.

## Telegram interface

The optional Telegram adapter lets allowlisted Telegram users chat with the same NotX response core. It is chat-only and cannot run local tools or terminal commands.

Install the optional dependency:

```sh
python -m pip install -e ".[telegram]"
```

Create a Telegram bot using BotFather, then configure its token and trusted user IDs:

```sh
notx telegram --configure
notx telegram
```

The bot accepts normal text messages from configured users. Chat IDs are optional; when configured, messages are accepted only from those chats. Keep the bot token private. Remote terminal control and remote approval notifications are not enabled.

## Local API gateway

Start the authenticated local HTTP API:

```sh
notx gateway
```

By default, it listens on `127.0.0.1:8765` and prints a bearer token at startup. Keep this token private.

Available endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/health` | Health check |
| `POST` | `/v1/chat/completions` | Send a chat request |

The chat endpoint expects a JSON request body with a `messages` array containing at least one user message. Requests require the bearer token. The gateway validates and bounds request data, limits concurrent handlers, and enforces client read timeouts.

Stop the gateway with `Ctrl+C`.

**Do not expose this gateway directly to the public internet.** Remote authentication, TLS termination, production rate limiting, and deployment hardening are not implemented.

## Emergency stop and resume

Stop new NotX chat/API requests:

```sh
notx stop
```

Check the current state:

```sh
notx status
```

Resume requires two separate confirmations:

```sh
notx resume
```

The emergency stop marker blocks new NotX requests and is monitored by the terminal runner for an active command process group. It does not terminate unrelated processes on the machine.

## Configuration and data locations

By default, NotX stores its local configuration and data under:

| Data | Default location |
|---|---|
| Configuration and provider credentials | `~/.notx/config.json` |
| Saved notes | `~/.notx/memory.json` |
| Emergency stop marker | `~/.notx/STOP` |

Set `NOTX_HOME` before starting NotX to use another data directory. Keep this directory private. Do not commit configuration files, provider credentials, Discord tokens, or other secrets.

## Security model and current limitations

NotX is designed to operate within permissions granted by its operator. AI inference and local command execution are separate capabilities.

### Safeguards in the current build

- Provider credentials are stored in local configuration and are not printed by `notx status`.
- Provider URLs are validated; redirects are rejected and unsafe endpoint configurations are restricted.
- Configuration and memory updates use locked, atomic writes and restrictive file permissions where supported.
- The API gateway binds to loopback by default and requires a bearer token for chat requests.
- Gateway request sizes, message counts, total body-read time, and concurrent handlers are bounded; local storage failures return safe errors.
- Terminal commands are passed as argument arrays rather than through a shell and require explicit confirmation.
- Terminal access is disabled in Standard mode; Custom mode requires a per-tool grant.
- The emergency stop blocks new NotX requests and the terminal runner monitors the stop state.
- Discord requests are checked against configured user and optional channel allowlists, with bounded sessions and per-user rate limiting.
- Memory note count and note size are bounded.

### Important limitations

- **Limited autonomous tools:** the terminal agent can list/read workspace files, create new files, and request argv-based terminal commands. Terminal commands always require high-risk approval; this is not unrestricted computer control.
- **No browser automation:** browser control and web-research automation are not implemented.
- **Limited Android controls:** ADB can inspect authorized devices and perform approved taps, restricted text entry, and allowlisted key events. App workflows, screenshots, accessibility inspection, and full device automation are not implemented.
- **Limited messaging integrations:** allowlisted Discord and Telegram chat adapters are available, but neither can execute local tools or send remote approval prompts. Messaging automations are not implemented.
- **No always-on service manager:** `notx run` and the Discord adapter are foreground processes, not managed daemons.
- **Full System is not root:** it does not bypass OS, Android sandbox, or account permissions.
- **Local API only:** the gateway is not hardened for public internet deployment.
- **Platform validation:** a Windows/Linux CI matrix is configured, but the latest GitHub Actions jobs have not completed yet. Termux still requires testing on a real Android installation.

Review the [Security model](docs/SECURITY.md) before enabling local capabilities. See [Architecture](docs/ARCHITECTURE.md) for the runtime flow and module responsibilities.

## Development and tests

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:ead7126e95d9bcbf7dec49c9fef18c8bf2367336b60c9110ee8426a894c5ae12 -->

Clone the repository and activate its virtual environment, then install development dependencies:

<!-- /coderabbit-ai-generated:v1 -->

```sh
python -m pip install -e ".[dev]"
```

Run compilation and the test suite:

```sh
python -m compileall -q src
pytest -q
```

The [GitHub Actions workflow](.github/workflows/tests.yml) builds the wheel and runs tests on Ubuntu with Python 3.11–3.14, and on Windows and Intel macOS with Python 3.11 and 3.14. Termux is not covered by that matrix and must be tested on a real Android installation.

## Roadmap

The following are future areas of work and are **not available as completed features in the current build**:

- Broader permission-enforced tool catalog, browser automation, and full desktop/computer control.
- Remote asynchronous approval notifications and decisions through Telegram/Discord; current reminders are local terminal prompts.
- Skill search/discovery, commit pinning, provenance/integrity verification, automatic updates, and richer skill management.
- Browser automation and research workflows.
- Telegram/Discord workflow automations and additional service integrations (current adapters are chat-only).
- More advanced memory and persistent task management.
- Broader Windows, Termux, and device-specific validation.
- More capable local environment diagnostics, automatic dependency installation, and guided repair.
- ADB-based mobile automation, browser control, and Telegram integration.

## Troubleshooting

### `notx` command is not found

Make sure the virtual environment is activated and that you installed the package from the repository directory:

```sh
python -m pip install -e ".[dev]"
```

On Windows PowerShell, activate it with:

```powershell
.\.venv\Scripts\Activate.ps1
```

On Linux or Termux:

```sh
source .venv/bin/activate
```

### Python version is too old

Check the version:

```sh
python --version
```

Install Python 3.11 or newer, create the virtual environment again with that interpreter, and reinstall NotX.

### Private repository clone is denied

Confirm that you are signed in to the correct GitHub account and that the account has access:

```sh
gh auth status
```

If needed, authenticate again:

```sh
gh auth login
```

### Provider configuration fails

Check the provider name, exact model identifier, API endpoint, network connection, and provider account billing. Reconfigure with:

```sh
notx model --provider PROVIDER_NAME --name MODEL_NAME
```

For custom endpoints, also provide `--base-url`. Never share your API key when asking for help.

### Discord bot does not respond

- Confirm that the optional dependency is installed.
- Confirm Message Content Intent is enabled in the Developer Portal.
- Check that the bot is online and can read/send messages in the channel.
- Check the configured trusted user IDs and optional channel IDs.
- Use the `!notx ` message prefix.

## Contributing

Bug reports and focused feature proposals are welcome. Open an issue before starting a large change. Do not include API keys, access tokens, private configuration, or personal data in issues or pull requests.

## License

No license has been added yet. Reuse, modification, and redistribution permissions should not be assumed until a license is selected and committed.

---

<p align="center"><sub>NOTX — Objective-driven AI, under operator control.</sub></p>
