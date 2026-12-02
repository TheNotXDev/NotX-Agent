<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:02e6283011e5a03a2925e3029787c20e61922152f3c7885fc4568fc072162275 -->

# NotX Autonomy Foundation

This document distinguishes implemented foundations from planned autonomous features.

## SOUL.md

The repository ships a default `SOUL.md`. The operator may override it with `~/.notx/SOUL.md` (or `$NOTX_HOME/SOUL.md`). NotX reads it as identity and behavior context. It is not a permission file and cannot override tool authorization, emergency stop, or safety policy.

## Approval policy foundation

The configuration key `approval.mode` supports:

- `always_ask` (default): routine low/medium-risk actions require approval.
- `always_approval`: routine low/medium-risk actions may proceed without repeated prompts.

High- and critical-risk actions always require an explicit `Approve` response. The approval module retries unanswered terminal prompts after five minutes, with three reminders by default (four total attempts), then cancels. An explicit Cancel/No response cancels immediately. Missing input is never consent. This is synchronous terminal prompting, not a remote asynchronous notification service.

## Skills foundation

A skill is a directory containing a `SKILL.md` instruction document. The manager can discover valid local skills, inspect a manifest, install from a local directory or a supplied public GitHub repository URL, and remove an installed skill after approval. Remote installs clone without submodules and copy only `SKILL.md`; repository code is not executed. Search/discovery, commit pinning/signature verification, automatic updates, and executable skill plugins are not implemented.

## Objective tool loop

The CLI objective runner gives the model explicit instructions to plan safe steps, select registered tools, respect permissions and approvals, reassess results, recover from ordinary tool errors, verify important outcomes, and distinguish completed work from remaining work. Ordinary tool exceptions are returned as structured tool feedback instead of aborting the entire loop. Objective and tool lifecycle metadata is recorded locally without prompts, arguments, command text, tool output, or credentials.

The terminal agent now supports a bounded tool loop for listing workspace directories, reading UTF-8 text files, creating new files without overwriting, and running argv-based terminal commands when terminal permission is granted. Model-requested terminal commands are always high-risk and require the exact `Approve` response. Workspace file tools are confined to the configured workspace; the default workspace is the directory from which NotX is launched.

## Messaging and mobile foundations

Discord and Telegram adapters are deferred and have no V1 CLI routes. ADB support can list authorized devices, read basic device properties, and perform approved taps, restricted text entry, and allowlisted key events. These adapters do not provide remote terminal execution or remote approval prompts.

## Not yet implemented

- Broader autonomous model tool set and additional provider-specific tool-call compatibility.
- Remote GitHub skill search/discovery, commit pinning, and provenance/integrity verification.
- Broader environment-aware dependency installation, setup orchestration, and automatic repair.
- Remote asynchronous approval notifications and approvals across Discord/Telegram interfaces (current reminders are synchronous terminal prompts).
- Browser automation, ADB app workflows/screenshots/accessibility inspection, Telegram/Discord workflow automation, and broader external integrations.
- Managed background service and cross-interface task orchestration.

Do not describe these roadmap items as working features until implementation and platform tests confirm them.


## Environment and dependency installer

`environment.py` detects the operating system, supported package manager, and common tools. The installer accepts only a fixed allowlist (`git`, `python`, `adb`, `curl`, `ffmpeg`), uses package-manager argument arrays, requires the configured approval policy, refuses automatic sudo/elevation, and <!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:875878cd58c31b13ea1ab29d65d50c3352ad9389d68e0932357064ce39a39895 -->

probes the detected executable for a usable version after installation

<!-- /coderabbit-ai-generated:v1 -->. Unsupported OS/package mappings fail closed.


<!-- /coderabbit-ai-generated:v1 -->