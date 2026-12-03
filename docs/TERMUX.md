# Termux setup and operator acceptance

Termux is **not yet platform-verified** for NotX V1. Hosted Linux CI does not establish Android/ARM64 compatibility. Use a real Android device and record failures as evidence.

## 1. Prepare Termux

Install Termux from one trusted source (F-Droid or official Termux GitHub releases). Keep add-ons from the same source.

```sh
pkg update && pkg upgrade -y
pkg install -y git python
termux-info
uname -m
python -VV
```

NotX requires Python 3.11 or newer. Do not run it as root.

## 2. Clone the public repository

GitHub CLI and GitHub sign-in are not required for this public HTTPS repository.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:c7a03c499fb3ca03dfb6cc1a9bd1546d48489d0c55dde17b5ef8142a6ea9d300 -->

```sh
cd ~
git clone --branch integration/v1-final-candidate --single-branch https://github.com/TheNotXDev/NotX-Agent.git
cd NotX-Agent
git rev-parse HEAD
```

<!-- /coderabbit-ai-generated:v1 -->

Record the 40-character SHA printed by `git rev-parse HEAD` as `EXPECTED_SHA` during the first platform run. For every repeat run or other platform, use the same recorded commit rather than a moving branch tip:

```sh
git fetch origin
git checkout --detach EXPECTED_SHA
git rev-parse HEAD
```

Replace `EXPECTED_SHA` with the exact recorded value and stop if the printed SHA differs. If the candidate changes, record a new SHA and restart acceptance on every platform. A hosted CI result does not replace the physical-device test.

## 3. Install in an isolated environment

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip setuptools wheel
python -m pip install -e ".[dev]"
mkdir -p "$HOME/.notx-termux-test"
chmod 700 "$HOME/.notx-termux-test"
export NOTX_HOME="$HOME/.notx-termux-test"
```

## 4. Verify installation

```sh
python -m compileall -q src
python -m pytest -q -rs
notx --help
notx status
notx doctor
notx env --verify
notx setup
```

Record each command's exit status. A successful Linux run is not a Termux pass.

## 5. Configure a model

For a local OpenAI-compatible endpoint:

```sh
notx model --provider local --name MODEL_NAME --base-url http://127.0.0.1:8080/v1
notx model --verify
```

For a hosted provider, use the exact supported provider and model identifier. The API key is requested through hidden input. Hosted calls may incur charges; use only an account and spending limit approved by its owner. NotX does not download model weights or install an inference server.

## 6. Core behavior checks

Use a disposable workspace and non-secret marker files.

- Start with `notx acc standard` and `notx run --project alpha`.
- Ask NotX to read a known marker; verify the exact result and recorded tool outcome.
- Exit with `/exit`; reopen using `notx run --project alpha --conversation CONVERSATION_ID`.
- Confirm the conversation cannot be reopened under another project.
- Test supported instruction skills with `notx skills install PATH`, then `notx skills list`; pass the installed skill directory path shown by that command to `notx skills inspect PATH_TO_INSTALLED_SKILL`.
- Test attachment import, listing, export, conversation deletion, backup, and restore into a fresh empty state directory using the `notx-conversations` CLI.
- Run `notx acc custom`, then grant `write_text_file` and `terminal` with `notx acc --allow-tool TOOL` before testing those tools.
- Deny one file-write approval and confirm no file appears; approve a second disposable write and verify its bytes.
- Run a harmless nonzero terminal command and confirm NotX reports failure, not success.

## 7. Emergency STOP

Use two Termux sessions with the same absolute `NOTX_HOME` and virtual environment. In session A, run an explicitly approved long-running terminal command:

```sh
notx acc custom
notx acc --allow-tool terminal
notx terminal -- python -c "import os,time; print(os.getpid(), flush=True); time.sleep(120)"
```

In session B:

```sh
notx stop
```

Record the first command's exit status and verify its PID is no longer running. Resume only after two separate confirmations:

```sh
notx resume
```

Also test STOP during a long model request. Do not claim that remote provider billing is cancelled; that is provider-specific.

## 8. Evidence to report

Record exact commit SHA, device model, Android version, `termux-info`, `uname -m`, `python -VV`, commands, exit codes, redacted output, and whether a real device or test double was used. Report crashes, unsupported dependencies, storage/locking issues, child processes surviving STOP, and unexpected network requests.

Never attach API keys, `config.json`, gateway tokens, private prompts, or personal data. This test establishes compatibility only for the tested device/software combination.
