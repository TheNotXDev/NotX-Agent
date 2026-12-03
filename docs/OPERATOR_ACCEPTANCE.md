# V1 operator acceptance

This checklist is for native operator acceptance, not CI. Record the exact candidate SHA, date, OS/device, CPU architecture, Python version, commands, exit codes and redacted output. Do not attach credentials, config files, gateway tokens, private prompts or personal data.

## Candidate checkout

The repository is public; GitHub CLI and sign-in are not required.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:92a134abd8165719afaafa1773796c40d181b88f509f8a827558e2bbf63c3320 -->

```sh
git clone https://github.com/TheNotXDev/NotX-Agent.git
cd NotX-Agent
git fetch origin refs/heads/integration/v1-final-candidate:refs/remotes/origin/integration/v1-final-candidate
git switch --detach refs/remotes/origin/integration/v1-final-candidate
git rev-parse HEAD
```

<!-- /coderabbit-ai-generated:v1 -->

Record the printed 40-character SHA as `EXPECTED_SHA` during the first platform run. For every later platform or repeat run, fetch the branch but check out the recorded SHA rather than its moving tip:

```sh
git fetch origin
git checkout --detach EXPECTED_SHA
git rev-parse HEAD
```

Replace `EXPECTED_SHA` with the exact recorded value and stop if the printed SHA differs. If the candidate changes, record a new SHA and restart acceptance on every platform.

## Environment and installation

On Termux, first record `termux-info`, `uname -m`, Android version/device model, and `python -VV`. On Windows, record the Windows build and Python architecture. On macOS, record macOS version and CPU architecture.

Create a private state directory outside the checkout. Use the same absolute `NOTX_HOME` in both sessions for STOP tests.

POSIX:

```sh
python3 -m venv .venv
. .venv/bin/activate
mkdir -p "$HOME/.notx-acceptance"
chmod 700 "$HOME/.notx-acceptance"
export NOTX_HOME="$HOME/.notx-acceptance"
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
python -m compileall -q src
python -m pytest -q -rs
notx --help
notx setup
notx status
notx doctor
notx env --verify
```

Windows PowerShell:

First verify the selected interpreter is Python 3.11 or newer. Use `py -0p` to list installed versions and choose one (for example, `py -3.11` or `py -3.12`). If the Python launcher is unavailable, verify `python --version` and use `python` instead.

```powershell
py -3.11 -m venv .venv  # replace 3.11 with the selected installed supported version
.\.venv\Scripts\Activate.ps1
$env:NOTX_HOME = "$HOME\.notx-acceptance"
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
python -m compileall -q src
python -m pytest -q -rs
notx --help
notx setup
notx status
notx doctor
notx env --verify
```

Record each exit code. Run the wheel build and installed-CLI checks from the repository's CI workflow as a separate packaging check.

## Provider verification

Use either a local OpenAI-compatible endpoint or an account/model and spending limit explicitly approved by its owner. Configure interactively so the API key is entered only through hidden input. Then run:

```sh
notx model --verify
```

Record the provider/model identifier, safe result and exit status. Do not claim hosted verification from adapter fixtures or a local endpoint. NotX setup does not download model weights or install an inference server.

## Core acceptance

Use a disposable workspace and non-secret marker files.

1. Run `notx acc standard` and `notx run --project alpha`.
2. Ask NotX to read a known marker file. Verify the exact contents and corresponding recorded tool outcome.
3. Exit with `/exit`; reopen with `notx run --project alpha --conversation ID`.
4. Confirm the conversation cannot be reopened under a different project.
5. Install and inspect a local instruction-only skill. Verify its manifest and permission behavior; test removal.
6. Select Custom access and grant `write_text_file` before testing file-write approval. Deny one requested write and verify no file is created; approve a second disposable write and verify its bytes.
7. Grant the terminal tool in Custom access before testing terminal approval. Test a nonzero terminal command and verify it is reported as failure, not success.
8. Test conversation attachment import/list/export, deletion cascade, backup and restore into a fresh empty state directory using `notx-conversations`.

## Emergency STOP

Use two sessions with the same absolute `NOTX_HOME` and virtual environment. In session A, run an explicitly approved long-running terminal command:

```sh
notx acc custom
notx acc --allow-tool terminal
notx terminal -- python -c "import os,time; print(os.getpid(), flush=True); time.sleep(120)"
```

In session A, wait until the command prints its PID and confirm that it is still running. Do not issue STOP after the command has already exited.

In session B, issue STOP while the process is still running:

```sh
notx stop
```

The first session must report exit status `130`. Verify that the printed PID no longer exists (`kill -0 PID` must fail on POSIX; in Windows PowerShell, `Get-Process -Id PID -ErrorAction SilentlyContinue` must return no process). An exit status of `0`, or a process that had already exited before STOP, is a failed test.

Resume only after the operator provides two separate confirmations when prompted:

```sh
notx resume
```

For model interruption, start a sufficiently long objective and confirm through the operator-controlled endpoint/provider dashboard that the request is still pending before issuing `notx stop` from the second session. Verify that the objective is marked failed/interrupted and that no final assistant response is accepted after STOP. A response that completes before STOP is not an interruption pass. A provider may continue processing or billing for a request it has already received; STOP does not remotely cancel that provider-side request.

## Product-scope exclusions: negative acceptance

Confirm the V1 install, CLI help, setup wizard and wheel do **not** offer Discord/Telegram bots or automation, voice/STT/TTS, graphical desktop UI, executable third-party plugin lifecycle, scheduler/recurrence, browser automation, remote approvals, desktop/computer control, Web/PWA dashboards, autonomous self-improvement/self-modifying code, or advanced phone/app automation. These are excluded from the NotX product plan and have no implied V2/V3/V4 commitment. Legacy source files may remain inert only for compatibility tests; they must not become runtime or installation dependencies.

## Platform result

Record a separate result for each real native target: Linux, Windows, macOS, and Android ARM64 Termux. Hosted CI on Windows/macOS is useful automated evidence but is not a substitute for an operator session. A platform is accepted only after the relevant checks above pass on that platform.
