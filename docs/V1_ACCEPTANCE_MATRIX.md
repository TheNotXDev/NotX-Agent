# NotX V1 acceptance matrix

Evidence snapshot: 2026-12-03. This matrix distinguishes implementation, CI, live tests and native operator acceptance. A scoped PASS is not a full V1 release sign-off.

| ID | Area | Result | Evidence and remaining limit |
|---|---|---|---|
| 01 | Installation and guided setup | CI-TESTED | Isolated wheel and installed CLI checks; setup selection/cancellation tests. Native installs still require operator runs. |
| 02 | Hosted provider connectivity | BLOCKED | No Owner-approved hosted account/model and spending limit. Adapter fixtures are not live-provider evidence. |
| 03 | Local model configuration | LIVE-TESTED (limited) | Real CPU inference with llama.cpp and Qwen2.5-0.5B-Instruct Q4_K_M. General model/hardware compatibility is not established. |
| 04 | Objective planning and verification | PARTIAL | CLI tool rounds persist ordered tool identities and verify recorded outcomes. Whole-objective deadlines and broader semantic completion verification remain unfinished; gateway execution journaling is incomplete. |
| 05 | Tool registry and execution | CI-TESTED | Twelve built-in tool schemas dispatch through permission checks. Workspace creation verifies bytes; nonzero command exit is failure. |
| 06 | Access profiles and approvals | CI-TESTED | Standard/Custom/Full profiles, per-tool grants, denied/revoked/interrupted action tests and high-risk approvals. |
| 07 | Dependency handling | PARTIAL | Allowlisted host dependency checks/install and hash-checked offline wheel install into a project venv are implemented. General dependency repair is not established and must remain bounded to V1 needs. |
| 08 | Instruction skills | CI-TESTED | Pinned Git fixture, manifest validation, OS/Python constraints, local read/install/remove and path/symlink protections. Native filesystem acceptance remains required. |
| 09 | Conversations and attachments | CI-TESTED | Continuation, project scoping, migration, attachment import/list/export, cascade deletion, search, backup and restore tests. Separate people sharing one OS account still need separate OS accounts/private state. |
| 10 | Emergency STOP and subprocesses | CI-TESTED / Linux LIVE-TESTED | Supervised POSIX groups and Windows child trees tested. Native platform runs remain required; Windows descendants after leader exit need further verification. |
| 11 | Bounded read recovery | LIVE-TESTED (narrow) | Local model recovered from one named file-read failure to one operator-named alternative. No side-effect replay or automatic paid-model retry. |
| 12 | Android ARM64 Termux | BLOCKED | No physical Android/Termux acceptance run. |
| 13 | Native Windows/macOS/Linux operator acceptance | BLOCKED | Hosted CI is not a substitute for native operator sessions. |
| 14 | Excluded interfaces | PASS (negative check) | No active V1 CLI/dependency path for excluded integrations. Legacy adapter files are inert. |
| 15 | Integrated regression/package verification | CI-TESTED on cited candidate only | PR #14 candidate SHA `3a3c754a0b65c7a693eb4a50ef5c09adfa6eb050`: [workflow 47051908290](https://github.com/TheNotXDev/NotX-Agent/actions/runs/47051908290), 9/9 jobs passed. Re-run after every subsequent code/documentation commit and verify the final exact SHA. |

## V1 completion blockers

1. Finish whole-objective deadline enforcement and completion verification; keep the bounded CLI tool-round journal and add durable gateway objective journaling/lifecycle reporting.
2. Decide and implement only the bounded dependency-repair behavior actually required for V1 supported environments; do not build a universal package manager.
3. Expand local-model compatibility and recovery tests across supported OpenAI-compatible and Anthropic tool-call response formats without automatic side-effect replay.
4. Verify Windows process descendants when the leader exits before descendants, and close any remaining STOP/supervisor gaps.
5. Resolve/revalidate the outstanding PR #6 review threads and all current PR #13/#14 review findings.
6. Run native operator acceptance on Android ARM64 Termux, Windows and macOS. Record exact OS/device, Python version, commands and exit codes.
7. Run a live hosted-provider check only after the Project Owner approves the account, model and spending limit.
8. Run the complete integrated test suite, wheel build and installed CLI checks on one final exact candidate SHA; then obtain explicit Project Owner acceptance.

## Features excluded from the NotX product plan

The following are not V1 features and have no implied V2/V3/V4 roadmap commitment:

- Voice, speech-to-text and text-to-speech.
- Discord or Telegram bots, messaging automation or remote approvals.
- Executable third-party plugin lifecycle.
- Scheduler, recurring tasks or background automation service.
- Browser automation, web research automation or remote computer use.
- Desktop/computer control and advanced Android app automation, screenshots or accessibility workflows.
- Web/PWA dashboard and gradient dashboard branding.

Legacy source files may remain inert where required for compatibility or negative tests. They must not be installed, activated, advertised as available features, or treated as future roadmap commitments.

## Evidence definitions

- **IMPLEMENTED** — code exists.
- **CI-TESTED** — the named GitHub workflow passed on the exact cited commit.
- **LIVE-TESTED** — a real process/model/provider was exercised; fixtures do not qualify.
- **PLATFORM-VERIFIED** — an operator completed the procedure on the named native OS/device.
- **OWNER-ACCEPTED** — the Project Owner explicitly approved the final candidate.

A green PR workflow alone does not mean V1 is complete or released.
