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

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:26d0e903276aed9e0bfc4f3d1abecf9afa7b25d5b686f2c1882796b2290fb66f -->

A skill is a directory containing a `SKILL.md` instruction document. The manager can discover valid local skills, inspect a manifest, install from a local directory or a supplied public GitHub repository URL, and remove an installed skill after approval. Remote installs clone without submodules and copy only `SKILL.md`; repository code is not executed. CLI installs support an explicit commit pin. See [local operations](V1_LOCAL_OPERATIONS.md) for metadata and constraints. Remote catalogs, signatures, updates and executable plugins are deferred.

<!-- /coderabbit-ai-generated:v1 -->

## Objective tool loop

The CLI objective runner gives the model instructions to plan bounded safe steps, select registered tools, respect permissions and approvals, reassess results, recover from ordinary tool errors where safe, verify recorded tool outcomes, and distinguish completed work from remaining work. The SQLite execution journal persists the ordered tool identities before dispatch and records outcomes; it does not prove arbitrary semantic success or replay interrupted side effects. Ordinary tool exceptions are returned as structured tool feedback instead of aborting the entire loop. Objective and tool lifecycle metadata is recorded locally without prompts, arguments, command text, tool output, or credentials.

The objective tool loop uses registered handlers for workspace operations, argv-based terminal commands, environment inspection and allowlisted package installation, instruction-skill management, and permission-gated ADB actions. Actual availability is constrained by the selected access profile, objective policy, approval checks and host OS permissions. Model-requested terminal commands are always high-risk and require the exact `Approve` response. Workspace file tools are confined to the configured workspace; the default workspace is the directory from which NotX is launched.

## Messaging and mobile foundations

Discord and Telegram adapters are deferred and have no V1 CLI routes. ADB support can list authorized devices, read basic device properties, and perform approved taps, restricted text entry, and allowlisted key events. These adapters do not provide remote terminal execution or remote approval prompts.

## Not yet implemented

- Whole-objective wall-clock deadlines, general dependency resolution/repair, broad hardware/model compatibility assessment, and robust recovery beyond explicitly named local-read alternatives.
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:75f19af0478c49951c5e23d53b064d79aba0560dc2aa30e51fa6fe9ff1809167 -->

- Remote skill catalog search and publisher signature verification.

<!-- /coderabbit-ai-generated:v1 -->
- General environment-aware dependency resolution and automatic repair beyond the allowlisted host installer and offline project-wheel workflow.
- Remote asynchronous approval notifications. Discord/Telegram approval interfaces are deferred and unavailable in V1.
- Browser automation, ADB app workflows/screenshots/accessibility inspection, and broader external integrations.
- Managed background service and cross-interface task orchestration. The gateway remains a local foreground service; durable gateway-to-conversation association is unfinished.

Do not describe these roadmap items as working features until implementation and platform tests confirm them.


## Environment and dependency installer

`environment.py` detects the operating system, supported package manager, and common tools. The installer accepts only a fixed allowlist (`git`, `python`, `adb`, `curl`, `ffmpeg`), uses package-manager argument arrays, requires the configured approval policy, refuses automatic sudo/elevation, and <!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:875878cd58c31b13ea1ab29d65d50c3352ad9389d68e0932357064ce39a39895 -->

probes the detected executable for a usable version after installation

<!-- /coderabbit-ai-generated:v1 -->. Unsupported OS/package mappings fail closed.


<!-- /coderabbit-ai-generated:v1 -->