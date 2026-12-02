# Termux V1 operator acceptance

This checklist is for the NotX V1 candidate on a real Android device. Termux compatibility is **not yet platform-verified**. Linux CI and desktop tests do not prove Android/ARM64 behavior. Record failures rather than treating them as expected passes.

## Prepare Termux

Install Termux from one trusted source (F-Droid or the official Termux GitHub releases). Keep Termux and add-ons from the same source.

```sh
pkg update && pkg upgrade -y
pkg install -y git python
termux-info
uname -m
python -VV
```

NotX requires Python 3.11 or newer. If Termux supplies an older Python, stop and resolve that prerequisite before continuing. Do not run NotX as root.

## Get the audited candidate

The repository is public; an HTTPS clone does not require GitHub CLI authentication.

```sh
cd ~
git clone https://github.com/TheNotXDev/NotX-Agent.git
cd NotX-Agent
git fetch origin
git switch --detach fc11cfd901e70d32654b47a27ef8dba2661e3eb7
git rev-parse HEAD
```

The pinned SHA is the audited V1 candidate snapshot. If testing a newer candidate, record its exact SHA; do not silently substitute the default branch.

## Install in isolation

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
mkdir -p "$HOME/.notx-termux-test"
chmod 700 "$HOME/.notx-termux-test"
export NOTX_HOME="$HOME/.notx-termux-test"
```

## Run checks

```sh
python -m compileall -q src
python -m pytest -q -rs
notx --help
notx status
notx doctor
notx env --verify
notx setup
```

Record each command's exit code. A failure on Android is evidence to investigate, not a pass.

## Verify a model

For a local OpenAI-compatible server:

```sh
notx model --provider local --name YOUR_MODEL_NAME --base-url http://127.0.0.1:8080/v1
notx model --verify
```

For a hosted provider, use its exact supported identifier and model name:

```sh
notx model --provider openai --name YOUR_MODEL_NAME
notx model --verify
```

The API key is requested through hidden input. Hosted verification may incur charges; use only an account and spending limit approved by its owner. NotX does not download model weights or install an inference server.

## Verify core behavior

Use a disposable workspace and non-secret marker files.

- Run `notx acc standard` and `notx run --project alpha`.
- Ask NotX to read a known marker file; verify the returned content and recorded tool outcome.
- Exit with `/exit`, then reopen using `notx run --project alpha --conversation CONVERSATION_ID`.
- Confirm the conversation cannot be reopened under another project.
- Test instruction-only skills using `notx skills install PATH`, `notx skills list`, and `notx skills inspect NAME`. Review the source before approving installation.
- Deny a workspace file-write approval and confirm no file appears. Repeat with a disposable file and approve; verify its bytes outside the agent.
- Test `notx-conversations attach ID FILE`, `notx-conversations attachments ID`, and `notx-conversations backup BACKUP_PATH`. Restore only into a fresh empty NotX state directory.

## Verify emergency STOP

Use two Termux sessions with the same `NOTX_HOME`. In session A:

```sh
notx acc custom
notx acc --allow-tool terminal
notx terminal -- python -c "import os,time; print(os.getpid(), flush=True); time.sleep(120)"
```

Approve the command. In session B, activate the same environment and run:

```sh
notx stop
```

Record the first session's exit code and verify the printed PID is no longer running. Resume only after two separate confirmations:

```sh
notx resume
```

Also test STOP during a long model request. Do not claim remote provider billing is cancelled; that is provider-specific.

## Evidence to report

Record exact commit SHA, Android version/device model, `termux-info`, `uname -m`, `python -VV`, exact commands, exit codes, redacted output, and whether each test used a real device or a test double. Report crashes, storage/locking failures, unsupported dependencies, surviving child processes, and unexpected network requests. Never attach API keys, `config.json`, gateway tokens, private prompts, or personal data. A Termux result applies only to the tested device/software combination; it does not establish Windows or macOS acceptance.
