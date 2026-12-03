<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:973ac30f2f35bc92c6d34c1a067308c44464535cc4d4277274b030bc27a48b6d -->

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

**You Set the Goal. I'll Find My Path.** NotX is a local-first terminal agent with a bounded tool loop. The operator controls provider choice and tool permissions. Terminal execution, host-package installation and remote skill downloads require explicit high-risk approval.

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
- A permission-gated ADB mobile-control foundation.
- An editable `SOUL.md` identity profile.
- A local `SKILL.md` discovery and installation foundation.
- A bounded objective tool loop with workspace file operations, environment inspection, allowlisted dependency installation, local/GitHub skill installation, and permission-gated ADB device discovery/info/tap actions.
- Configurable routine-action approval mode, with explicit approval always required for high-risk actions. Always Approval never disables high-risk confirmation.
- Automated tests and a GitHub Actions test workflow.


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
- [Local API gateway](#local-api-gateway)
- [Emergency stop and resume](#emergency-stop-and-resume)
- [Configuration and data locations](#configuration-and-data-locations)
- [Security model and current limitations](#security-model-and-current-limitations)
- [Development and tests](#development-and-tests)
- [V1 status and scope](#v1-status-and-scope)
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


> **Important:** A ChatGPT subscription does not include API credits for OpenAI or other hosted providers. Provider API usage and billing are separate.

---

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:b17fe71910573f7fffac85574cc050a60ef6dda6b2880c174212638602ef919c -->

# Installation

The repository is public. These instructions use the public HTTPS clone URL and the `integration/v1-final-candidate` branch, which currently contains the V1 candidate. This is a pre-release candidate, not a released or Owner-accepted build. The same clone command is used on Windows, Android/Termux, and Linux. For formal acceptance testing, record the exact SHA printed by `git rev-parse HEAD` and use that same revision across platforms.

Choose the instructions for your operating system. Follow the commands in order. Commands below assume a fresh installation unless stated otherwise.

## 1. Windows

These instructions use **PowerShell**. The same steps work on a Windows PC or Windows Server VPS with winget.

### Step 1 — Install Python and Git

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:31a89a6288b027710654db3675d3369aff7b5b2a78e57e3dd3a0a9cd02a836ef -->

Install Python 3.11 or newer and Git for Windows. Without winget, use the Windows installers from [Python](https://www.python.org/downloads/windows/) and [Git](https://git-scm.com/downloads/win), reopen PowerShell, and check the versions below. Install optional tools manually from their publishers, run `notx env --verify`, and use Windows Installed apps or their original package manager for removal. NotX does not uninstall host packages or download models.

<!-- /coderabbit-ai-generated:v1 -->

Open PowerShell and install both prerequisites with winget:

```powershell
winget install --id Python.Python.3.11 -e --accept-package-agreements --accept-source-agreements
winget install --id Git.Git -e --accept-package-agreements --accept-source-agreements
```

Close and reopen PowerShell so PATH changes are loaded. Confirm the tools:

```powershell
py -3.11 --version
git --version
```

Python 3.11 or newer is required. If `py -3.11` is unavailable, run `py -0p` and select an installed Python 3.11+ version in the virtual-environment command below.

### Step 2 — Clone the public repository

```powershell
cd $HOME
git clone --branch integration/v1-final-candidate --single-branch https://github.com/TheNotXDev/NotX-Agent.git
cd NotX-Agent
git rev-parse HEAD
```

**Re-testing the same candidate on another machine or later:** use the recorded SHA, never the moving branch tip:

```sh
git fetch origin
git checkout --detach CANDIDATE_SHA
git rev-parse HEAD
```

Replace `CANDIDATE_SHA` with the exact 40-character SHA recorded during the first checkout and verify the printed value matches it. Every Windows, Linux and Termux acceptance run must use that same SHA. If the candidate changes, record a new SHA and restart acceptance for all platforms.

If you already have the repository cloned, use a clean checkout so existing work stays untouched, then run `git fetch origin` and `git checkout --detach CANDIDATE_SHA` using the SHA recorded on the first platform.

### Step 3 — Create and activate a virtual environment

```powershell
py -3.11 -m venv .venv  # replace 3.11 with your selected installed Python 3.11+ version
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation because of the execution policy, allow script activation for the current PowerShell process only, then activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

This change applies only to the current PowerShell process. It does not permanently change the system execution policy.

### Step 4 — Install NotX

```powershell
python -m pip install --upgrade pip setuptools wheel
python -m pip install --upgrade pip setuptools wheel
python -m pip install -e ".[dev]"
```



### Step 5 — Verify the installation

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

### Step 6 — Configure and launch NotX

```powershell
notx setup
notx model --provider openai --name YOUR_MODEL_NAME
notx run
```

Replace `YOUR_MODEL_NAME` with the exact model identifier supplied by your provider. The provider command prompts for the API key using hidden input; the key is not passed as a command-line argument.

To leave the interactive session, enter `/exit`.

---

## 2. Android with Termux

Use the current Termux app from a trusted source such as F-Droid or the official Termux GitHub releases. Avoid mixing Termux and add-on apps installed from different sources because Android signature mismatches can prevent them from working together.

### Step 1 — Install Termux

Install and open Termux. Grant Android permissions only when a feature genuinely requires them. Basic NotX CLI usage does not require root access.

### Step 2 — Update Termux packages

```sh
pkg update && pkg upgrade -y
```

### Step 3 — Install prerequisites

```sh
pkg install -y python git clang make pkg-config
```

Check the installed versions:

```sh
python --version
git --version
```

Python must be version 3.11 or newer.

### Step 4 — Clone the public repository

```sh
cd ~
git clone --branch integration/v1-final-candidate --single-branch https://github.com/TheNotXDev/NotX-Agent.git
cd NotX-Agent
git rev-parse HEAD
```

**Re-testing the same candidate on another machine or later:** use the recorded SHA, never the moving branch tip:

```sh
git fetch origin
git checkout --detach CANDIDATE_SHA
git rev-parse HEAD
```

Replace `CANDIDATE_SHA` with the exact 40-character SHA recorded during the first checkout and verify the printed value matches it. Every Windows, Linux and Termux acceptance run must use that same SHA. If the candidate changes, record a new SHA and restart acceptance for all platforms.

If you already cloned the repository, move into its directory and check out the exact SHA recorded on the first platform:

```sh
cd ~/NotX-Agent
git fetch origin
git checkout --detach CANDIDATE_SHA
git rev-parse HEAD
```

### Step 5 — Create and activate a virtual environment

```sh
python -m venv .venv
source .venv/bin/activate
```

When the environment is active, your shell prompt will usually show `.venv`.

### Step 6 — Install NotX

```sh
python -m pip install -e ".[dev]"
```



### Step 7 — Verify the installation

```sh
notx --help
notx status
notx doctor
python -m compileall -q src
pytest -q
```

### Step 8 — Configure and launch NotX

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
- Limited ADB foundations are available for authorized-device discovery, basic device information, and explicitly approved taps, restricted text entry, and allowlisted key events when ADB is configured. Full app workflows, screenshots, accessibility inspection, and unrestricted phone automation are outside the NotX product plan.
- Test platform-specific behavior on the actual Android device; passing Linux CI tests does not prove Termux compatibility.

---

## 3. Linux

The following commands use **Ubuntu 24.04+ or Debian 13+**, including a typical Ubuntu/Debian VPS. These releases provide Python 3.11 or newer from their standard repositories. On an older release or another distribution, first install Python 3.11+, its venv/pip support, and Git using that distribution's official package manager.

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

### Step 2 — Clone the public repository

```sh
cd ~
git clone --branch integration/v1-final-candidate --single-branch https://github.com/TheNotXDev/NotX-Agent.git
cd NotX-Agent
git rev-parse HEAD
```

**Re-testing the same candidate on another machine or later:** use the recorded SHA, never the moving branch tip:

```sh
git fetch origin
git checkout --detach CANDIDATE_SHA
git rev-parse HEAD
```

Replace `CANDIDATE_SHA` with the exact 40-character SHA recorded during the first checkout and verify the printed value matches it. Every Windows, Linux and Termux acceptance run must use that same SHA. If the candidate changes, record a new SHA and restart acceptance for all platforms.

### Step 3 — Create and activate a virtual environment

```sh
python3 -m venv .venv
source .venv/bin/activate
```



<!-- /coderabbit-ai-generated:v1 -->

### Step 4 — Install NotX

```sh
python -m pip install --upgrade pip
python -m pip install --upgrade pip setuptools wheel
python -m pip install -e ".[dev]"
```



### Step 5 — Verify the installation

```sh
notx --help
notx status
notx doctor
python -m compileall -q src
pytest -q
```

### Step 6 — Configure and launch NotX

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

NotX detects Termux, APT, DNF, Pacman, Homebrew, or Windows winget where available. It uses fixed package mappings and argument arrays, not shell command strings. <!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:bff0f8f804aaee429cc0a9a4d58b1b521236249f9ad73287ac0e791cc1d053df -->

Host package installations and remote skill downloads require the literal `Approve`, including when Always Approval is enabled.

<!-- /coderabbit-ai-generated:v1 --> NotX will not invoke `sudo` or silently elevate privileges. Some packages/platform combinations are intentionally unsupported and must be installed by the operator.

## First-time setup

Use Up/Down and Enter to select a profile or provider. Escape cancels without changing saved settings. On a basic or noninteractive terminal, or with `notx setup --line`, use the numbered choices or type the option name. Hosted secrets still require a terminal that supports hidden input. Setup detects host tools, shows installation and skill commands, and keeps the first model request explicit via `notx model --verify`.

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

Use `notx-conversations steps ID` for the latest recorded CLI tool attempts. Pending entries after a crash are not proof of execution and are never replayed automatically. To verify and recover a backup, use `notx-conversations restore BACKUP` from a fresh private NotX state directory. The command never replaces an existing database.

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
| `notx env --verify` | Probe installed runtime versions |
| `notx install git/python/adb/curl/ffmpeg` | Install one allowlisted host dependency after approval |
| `notx acc` | Show the current access profile |
| `notx acc standard` | Select Standard access |
| `notx acc custom` | Select Custom access |
| `notx acc full` | Select Full System preference |
| `notx acc --allow-tool terminal` | Allow the terminal tool in Custom mode |
| `notx acc --allow-tool mobile` | Allow ADB mobile controls in Custom mode |
| `notx acc --revoke-tool terminal` | Revoke terminal permission in Custom mode |
| `notx model` | Show provider settings |
| `notx model --provider NAME --name MODEL` | Configure a provider |
| `notx model --verify` | Verify the configured provider with one small request |
| `notx profile list` | List saved provider profiles |
| `notx profile save/use/remove NAME` | Manage a saved provider profile |
| `notx model-file import PATH.gguf --sha256 DIGEST --license REF` | Import a verified local GGUF copy; does not download or run it |
| `notx model-file remove DIGEST` | Remove a managed GGUF copy after approval |
| `notx project-install PATH.whl --sha256 DIGEST` | Install a reviewed offline wheel into the workspace environment |
| `notx policy suggest` | Suggest actions without dispatching objective tools |
| `notx policy ask` | Require approval for objective tool actions |
| `notx policy trusted --root PATH` | Allow only already-permitted workspace reads/listing without a prompt |
| `notx run` | Start the persistent terminal chat |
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
| `notx approval` | Show the routine-action approval mode |
| `notx approval always-ask` | Require approval for routine actions |
| `notx approval always-approval` | Enable routine low/medium-risk auto-approval after confirmation |
| `notx soul` | Show active SOUL.md instructions |
| `notx soul path` | Show the active SOUL.md file path |
| `notx soul edit` | Edit the operator-owned SOUL.md override |
| `notx skills list` | List installed local skills |
| `notx skills inspect PATH` | Inspect a local SKILL.md file |
| `notx skills install PATH` | Install a local skill manifest after confirmation |
| `notx skills install URL --revision SHA --subdir PATH` | Install a pinned instruction skill from a public GitHub repository |
| `notx skills remove NAME` | Remove an installed skill after confirmation |
| `notx terminal -- COMMAND` | Run one explicitly confirmed local command |
| `notx gateway` | Start the authenticated localhost API |
| `notx stop` | Enable the persistent emergency stop |
| `notx resume` | Resume after two separate confirmations |
| `notx update` | Show source update instructions |
| `notx-conversations new --project PROJECT` | Create a conversation |
| `notx-conversations list --project PROJECT` | List conversations in a project |
| `notx-conversations show ID` | Display a conversation |
| `notx-conversations search QUERY --project PROJECT` | Search conversation messages |
| `notx-conversations add ID --role user/assistant/system CONTENT` | Append a message |
| `notx-conversations delete ID` | Delete a conversation after confirmation |
| `notx-conversations steps ID` | Show recorded tool-step outcomes |
| `notx-conversations attach ID FILE` | Attach a local file to a conversation |
| `notx-conversations attachments ID` | List conversation attachments |
| `notx-conversations export-attachment ID ATTACHMENT_ID PATH` | Export an attachment without overwriting an existing path |
| `notx-conversations backup PATH` / `restore PATH` | Back up or restore conversation state |
| `notx-conversations cleanup-candidates` | Suggest inactive conversations without deleting them |
| `notx-conversations status` | Show storage size and database integrity |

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

Deletion and clearing require confirmation. Notes are stored locally and can be added to the agent's context. NotX V1 provides operator-managed local notes; autonomous self-organizing memory is outside the NotX product plan.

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

High- and critical-risk actions always require an explicit `Approve` response, even in Always Approval mode. In the terminal interface, unanswered approval prompts are repeated after five minutes, up to three reminders (four total attempts), then automatically cancelled. Remote asynchronous notification and approval services are outside the NotX product plan. No response is never treated as consent.

## Local skills

A skill is an instruction directory containing a `SKILL.md` file. The current foundation supports listing, inspecting, installing from a local directory, and removing installed skills:

```sh
notx skills list
notx skills inspect /path/to/my-skill
notx skills install /path/to/my-skill
notx skills install https://github.com/owner/repository --subdir path/to/skill
notx skills remove my-skill
```

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:83194aeef1e23eb947d8b56913094fbeb0c1529463251c4b10c2b152eaf901b3 -->

Installation and removal ask for confirmation. Only the validated `SKILL.md` file is copied; skill code is not executed. Remote installation from a supplied public GitHub repository URL is supported; NotX clones without submodules and copies only the selected `SKILL.md`, without executing repository code. Use a full Git commit with `--revision` to pin a CLI installation. Remote skill catalogs, publisher signatures and automatic skill updates are outside the NotX product scope. See [local operations](docs/V1_LOCAL_OPERATIONS.md).

<!-- /coderabbit-ai-generated:v1 -->

## Features outside the NotX product scope

Voice and speech interfaces, graphical desktop/Web/PWA UI, Discord/Telegram bots or automations, executable third-party plugins, schedulers, browser automation, desktop/computer control, remote approvals, autonomous self-improvement or self-modifying code, and advanced phone/app automation are excluded from V1. These exclusions are not roadmap promises. They have no V1 implementation and no V2/V3/V4 roadmap commitment. Legacy adapter source may remain inert for compatibility or historical tests; it is not an available product feature.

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

Screen taps, text input, and key events always require high-risk `Approve` confirmation, even in Always Approval mode. Text input and key events use strict allowlists. This is limited ADB interaction only. App-specific workflows, screenshots, accessibility-tree inspection, wireless pairing management, and background device management are not part of the NotX product scope.

## Local API gateway

Start the authenticated local HTTP API:

```sh
notx gateway
```

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:c65948a16db8fd4ba0402e9dde38deb2abbce3adcf68a1212c40caaf23b64d6a -->

The gateway listens on `127.0.0.1:8765` by default. It generates a token on first start if needed, saves it in the local configuration, and never prints it. To set a token you can also use in your client, run `notx gateway --configure-token` and enter at least 32 printable, non-space ASCII characters at the hidden prompt.

<!-- /coderabbit-ai-generated:v1 -->

Available endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/health` | Health check |
| `POST` | `/v1/chat/completions` | Send a chat request |

The chat endpoint expects a JSON request body with a `messages` array containing at least one user message. Requests require the bearer token. The gateway validates and bounds request data, limits concurrent handlers, and enforces client read timeouts.

Stop the gateway with `Ctrl+C`.

**Do not expose this gateway directly to the public internet.** The gateway is loopback-only; public deployment, TLS termination, remote authentication, production rate limiting and deployment hardening are outside the NotX product plan.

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
- Memory note count and note size are bounded.

### Important limitations

- **Limited autonomous tools:** the terminal agent can list/read workspace files, create new files, and request argv-based terminal commands. Terminal commands always require high-risk approval; this is not unrestricted computer control.
- **Browser/computer automation:** browser control and web-research automation are outside the NotX product plan.
- **Limited Android controls:** ADB can inspect authorized devices and perform approved taps, restricted text entry, and allowlisted key events. App workflows, screenshots, accessibility inspection, and full device automation are outside the NotX product scope.
- **Full System is not root:** it does not bypass OS, Android sandbox, or account permissions.
- **Local API only:** the gateway is not hardened for public internet deployment.
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:321b8e39e165b4ce11b01b92b66887182cb648f036169d6270bc48f2ba673835 -->

- **Platform validation:** [PR #13 run 47042839770](https://github.com/TheNotXDev/NotX-Agent/actions/runs/47042839770) tested the pinned installation snapshot. Hosted results do not establish native operator or physical Android acceptance.

<!-- /coderabbit-ai-generated:v1 -->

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

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:88333d5fcb00e31adebb98134827149fe0d858f43f61774b817cce92aa9abb85 -->

The tests workflow builds a wheel and runs Ubuntu, Windows and Intel macOS jobs. Check the run attached to the exact revision under test. Physical Android is outside this matrix.

<!-- /coderabbit-ai-generated:v1 -->

## V1 status and scope

V1 is an objective-driven local terminal agent. The current candidate includes guided setup, provider configuration, persistent conversations and attachments, operator notes, SOUL customization, Standard/Custom/Full access profiles, approvals, Emergency STOP, a bounded objective tool loop, workspace tools, supervised terminal execution, instruction-only skills, local model support, a restricted localhost gateway, limited ADB actions, backup/restore, and installation/diagnostics.

The V1 implementation is not yet fully accepted. Remaining gates are tracked in [the V1 acceptance matrix](docs/V1_ACCEPTANCE_MATRIX.md) and [the workstream register](docs/WORKSTREAM_B_PROGRESS.md). Remaining gates are broader local-model compatibility evidence, native operator acceptance on Windows, macOS, Linux and Android/Termux, live hosted-provider verification with Owner-approved credentials and budget, and explicit Project Owner acceptance. Check the latest PR #15 workflow for CI status on the current exact head.

Features listed under [Features outside the NotX product scope](#features-outside-the-notx-product-scope) are exclusions, not future roadmap promises.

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

### Provider configuration fails

Check the provider name, exact model identifier, API endpoint, network connection, and provider account billing. Reconfigure with:

```sh
notx model --provider PROVIDER_NAME --name MODEL_NAME
```

For custom endpoints, also provide `--base-url`. Never share your API key when asking for help.


## Contributing

Bug reports and focused feature proposals are welcome. Open an issue before starting a large change. Do not include API keys, access tokens, private configuration, or personal data in issues or pull requests.

## License

No license has been added yet. Reuse, modification, and redistribution permissions should not be assumed until a license is selected and committed.

---

<p align="center"><sub>NOTX — Objective-driven AI, under operator control.</sub></p>


<!-- /coderabbit-ai-generated:v1 -->