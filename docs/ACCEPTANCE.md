<!-- coderabbit-ai-generated:v1 -->

# Operator acceptance: actual devices and provider accounts

Record the revision under test, date, operator, environment and exit status. Preserve raw non-secret stdout/stderr. Never submit configuration files, bearer tokens, credentials, shell tracing, or terminal input recordings. An emulator/fixture response is not evidence about a paid account, and desktop Linux is not Termux.

## Clean checkout on Android

Use a supported Termux installation on a real Android device. The repository is public; GitHub CLI and GitHub sign-in are not required for cloning. Use a fresh private working directory and a clean operator account. Replace EXPECTED with the exact **published candidate SHA** supplied by the owner; a mismatch stops the run. Keep the phone awake during process tests.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:ebec622425cb35a610bd971b9524d1b7ee16448d8c8b7a9d4170f9e8ecd11c19 -->

```bash
pkg install -y git python
umask 077
work=$(mktemp -d)
cd "$work"
export LOG="$work/device.log" PYTHONUNBUFFERED=1
run() { { printf '\n$'; printf ' %q' "$@"; printf '\n'; } | tee -a "$LOG"; "$@" 2>&1 | tee -a "$LOG"; local code=${PIPESTATUS[0]}; printf 'exit=%s\n' "$code" | tee -a "$LOG"; return "$code"; }

run getprop ro.build.version.release
run getprop ro.build.version.sdk
run getprop ro.product.model
run termux-info
run python --version
run git clone https://github.com/TheNotXDev/NotX-Agent.git source
cd source
run git fetch origin refs/heads/integration/v1-final-candidate:refs/remotes/origin/integration/v1-final-candidate
read -rp 'Expected published candidate SHA: ' EXPECTED
run git checkout --detach "$EXPECTED"
run git rev-parse HEAD
test "$(git rev-parse HEAD)" = "$EXPECTED" || exit 1
run python -m venv .venv
source .venv/bin/activate
export NOTX_HOME="$work/state"
run python -m pip install -e '.[dev]'
run notx --help
run notx status
run notx doctor
run python -m compileall -q src
run python -m pytest -q -rs
run notx acc standard
run notx tools
run notx terminal -- pwd                  # expect 2; no execution
run notx acc custom
run notx acc --allow-tool terminal
run notx terminal -- pwd                  # Cancel: 1
run notx terminal -- pwd                  # Approve: 0
run notx acc --revoke-tool terminal
run notx terminal -- pwd                  # expect 2
run notx acc full
run notx tools
run notx acc custom
run notx acc --allow-tool terminal
```

<!-- /coderabbit-ai-generated:v1 -->

For a real foreground STOP check, run the next command with `Approve`. It prints its PID and `READY`; confirm it is still running before issuing STOP from a second Termux session using the same absolute venv and `NOTX_HOME` (`echo "$VIRTUAL_ENV" "$NOTX_HOME"`).

```bash
run notx terminal -- python -c 'import os,time; print(os.getpid(), "READY", flush=True); time.sleep(120)'
```

From session B, run `notx stop` while the process is still running. The first command must return exit status `130`; record the printed PID and verify that it no longer exists (`kill -0 PID` must fail). A normal exit status `0` or a command that exited before STOP is a failed test. Resume only after two separate confirmations:

```bash
run notx status
run notx run                              # stopped objective: nonzero
run notx resume                           # confirm both prompts separately
run python -m pytest -q -rs -k 'descendant or controlling_tty or stop_cli_interrupts'
run notx acc standard
```

Use the live procedure below for a real objective. Record actual skips and diagnostics; a missing Android command, unavailable PTY, or killed Termux session is an observed limitation. Do not substitute an Ubuntu result.

## Operator-controlled live provider

Use the Bash `run` recorder from the device section (set LOG to a private file). Create an empty NOTX_HOME with `export NOTX_HOME=$(mktemp -d)`. A reachable tool-capable endpoint and an operator-authorized account/model are prerequisites. Configure interactively without recording input. Record the requested identifier, safe output, exit status and provider-side request/model record when available. Capture each objective outcome as well as shell status.

```bash
mkdir -p "$NOTX_HOME"
scratch=$(mktemp -d)
cd "$scratch"
printf 'acceptance marker\n' > acceptance.txt
read -rp 'Provider (openai, anthropic, xai): ' PROVIDER
read -rp 'Approved model identifier: ' MODEL
run notx model --provider "$PROVIDER" --name "$MODEL" --verify
run notx model
run notx acc standard
run notx run
```

In the chat enter `Read acceptance.txt using the read_text_file tool and quote its contents.` Capture the real answer and matching tool-completed event in the private event log. Enter `/exit`. For a local/custom server use the corresponding provider name and add `--base-url "$BASE_URL"` at configuration. A model that does not emit a call is not a tool-call pass.

Run a second objective; once the operator-side provider dashboard or endpoint confirms the request is still pending, run `notx stop` from another shell using the same configuration. Verify that the objective fails, the log records `objective.failed`, and no final assistant response is accepted after STOP. Resume only after two separate confirmations. A response that completes before STOP is not an interruption pass. For a controlled error, use a temporary sibling NOTX_HOME, configure the same provider with an operator-reserved nonexistent model and run the verification command; expect nonzero and no key/response body disclosure. For a real timeout, use an operator-controlled delayed OpenAI-compatible endpoint that withholds a verification response for over 20 seconds, configure it via the local/custom flow and time `notx model --verify`. Record elapsed time and nonzero status. Do not claim that delayed live case if your provider cannot supply it. Restore the scratch profile or discard it securely afterwards.
