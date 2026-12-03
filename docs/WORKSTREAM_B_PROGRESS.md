<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:bfc5bd5b92034f83b45db145c124553986eb0b3f6d27541b13a88f3e9d811a61 -->

# NotX V1 workstream progress

## Remaining-work register — reconciliation on the PR #13 stack

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:9de1d49e4a67af4131da482fd5c8bbd60a0b4d4e496d151464930ec35d0fd85e -->

Recovery and restore changes at `354954deea14c3ca0cfa66574ec1fe99168e738d`; public installation snapshot `993aecb6ce5c210a1317aec7e337f1452317955a` passed [all nine jobs](https://github.com/TheNotXDev/NotX-Agent/actions/runs/47042839770). Current candidate runs are [listed by branch](https://github.com/TheNotXDev/NotX-Agent/actions/workflows/tests.yml?query=branch%3Afix%2Fv1-public-install-reconciliation); a green result on another SHA is insufficient.

| ID / priority | Modules | Evidence | Next action or limit |
|---|---|---|---|
| R1 P0 | conversations, restore tests | IMPLEMENTED — reject orphan SQLite sidecars and incorrect table/foreign key layouts. Four new regressions failed before the change and passed after. | Preserve damaged state separately; restore into a fresh directory. |
| R2 P0 | agent, V1 workflow tests | LIVE-TESTED — real local Qwen read a named alternative after an induced read failure. Two regressions prevent multiple corrective calls and repeated attempts after another failure. | No automatic replay of side effects or paid-model retries. |
| R3 P1 | README, security, acceptance and Termux guides | IMPLEMENTED — ordinary public clone; candidate instructions select an explicit revision. | Confirm candidate SHA before operator testing. |
| R4 P1 | regression/package matrix; tool_runtime and objective tests | CI-TESTED — Implementation revision `636bf638eb09a6e40f33c4bb82fa62e5e46c7f55`: [standalone nine-job CI](https://github.com/TheNotXDev/NotX-Agent/actions/runs/47051352706). On Ubuntu, each of Python 3.11–3.14 ran 274 tests successfully with five Windows-only skips; the narrower boundary review ran 68 tests successfully with three Windows-only skips. The wheel and both installed CLI entry points passed. | The authorized workspace snapshot is reused; directory handles pin file operations. Hosted runs and operator acceptance are distinct. |
| R5 P1 | hosted provider, ACLs, native runtime | BLOCKED — no owner-approved paid account/budget or physical/native operator sessions. | Operator: use the native checklist, inspect Windows ACLs, record Termux ARM64 installation, active STOP and real provider results; do not send secrets. |
| R6 P1 | dependency manager, plans, supervisor | IMPLEMENTED — inherited offline venv wheel verification and ordered CLI tool-round journal. | General dependency repair, whole-objective verification, gateway journaling and Windows descendants after a leader exits remain unverified or unfinished. |
| R7 future | messaging, voice, plugins, scheduler, browser, Web/PWA, desktop control, remote approvals | DEFERRED | No activation or implementation in this milestone. |



<!-- /coderabbit-ai-generated:v1 -->Earlier evidence below refers to the indicated revisions.


<!-- /coderabbit-ai-generated:v1 -->

Evidence snapshot: 2026-12-03 UTC. This tracker records the currently verified PR heads and distinguishes implementation, automated CI, live tests, and operator acceptance. It is not a declaration that V1 is complete.

## Current PR evidence

PRs #6, #10, #11 and #12 were re-fetched from GitHub; each is open, draft, mergeable and unmerged, with a successful nine-job workflow on its current head. PR #13 is the separate repository-wide cleanup PR and remains open, draft and unmerged; always inspect its latest head and workflow on GitHub before treating the cleanup as CI-verified.

| PR | Current head | Workflow run | Jobs |
|---|---|---|---|
| [#6 Objective safety](https://github.com/TheNotXDev/NotX-Agent/pull/6) | `ee914b175764fbe6e5eb15853a7bcf7ee81d2d51` | [46968697979](https://github.com/TheNotXDev/NotX-Agent/actions/runs/46968697979) | 9/9 passed |
| [#10 Conversation persistence](https://github.com/TheNotXDev/NotX-Agent/pull/10) | `f0c0cb7e835ff36f118d6250434e713124359a4f` | [46968694297](https://github.com/TheNotXDev/NotX-Agent/actions/runs/46968694297) | 9/9 passed |
| [#11 Skill storage](https://github.com/TheNotXDev/NotX-Agent/pull/11) | `b1931ddfcc2abefc2fa0b9fcac767aa689f4be0f` | [46968697539](https://github.com/TheNotXDev/NotX-Agent/actions/runs/46968697539) | 9/9 passed |
| [#12 V1 candidate](https://github.com/TheNotXDev/NotX-Agent/pull/12) | `280b990cdb2fa77664183eb1eff9d100c615f869` | [46970989563](https://github.com/TheNotXDev/NotX-Agent/actions/runs/46970989563) | 9/9 passed |

A green workflow proves only the jobs run on that commit. It does not resolve review threads, prove native operator acceptance, or establish every V1 product requirement. The CodeRabbit report says PR #6 still has 16 formally unresolved review threads; those require explicit reviewer resolution. No PR has been merged.

## Workstream status

| IDs | Area | Current status and remaining limit |
|---|---|---|
| B-01–03 | Objective loop, tool registry, access profiles and permissions | Implemented and CI-tested. Live Linux evidence exists for bounded tool use and approved workspace actions. Continue adversarial review of policy boundaries. |
| B-04 | Emergency STOP and subprocess supervision | Implemented and CI-tested; Linux live STOP evidence exists. Native Windows/macOS/Termux operator verification remains required. Detached processes and remote billing cancellation are outside the guarantee. |
| B-05–09 | Conversation history, continuation, projects, backup and integrity | Implemented and CI-tested through persistence work. Verify the final integrated candidate on native targets; user separation requires separate OS accounts/private state, not merely project IDs. |
| B-10 | Attachments and cleanup | Implemented and CI-tested; attachment index, export, cascade deletion and backup/restore have test evidence. Confirm on native operator targets. |
| B-11–14 | Providers, profiles, local models, retry/fallback behavior | Provider configuration and adapter fixtures are implemented. Local llama.cpp/Qwen inference has Linux live evidence. Hosted-provider live verification is still blocked on an owner-approved account/model and spending limit. General hardware/model compatibility is not established. |
| B-15–16 | Voice/STT/TTS and messaging voice | Deferred and not part of the current V1 scope. No voice runtime, providers, or setup/install steps should be exposed as available V1 functionality. |
| B-17 | Instruction skills | Implemented and CI-tested, including pinned installs and path/symlink protections. Native filesystem/reparse-point acceptance remains useful. |
| B-18 | Executable plugin lifecycle | Deferred. The current registry and built-in handlers are not an executable third-party plugin system. Do not advertise plugin installation or lifecycle commands. |
| B-19 | Scheduler and recurring tasks | Deferred. Conversation history and audit records are not a scheduler. Do not expose scheduler setup or commands as V1 functionality. |
| B-20 | Setup, diagnostics and optional dependencies | Guided setup and allowlisted dependency checks/install are implemented and CI-tested. The public install guide must not require GitHub CLI, Discord/Telegram extras, or model downloads. Native install/uninstall behavior remains operator-tested only. |
| B-21 | Android ARM64 Termux | Blocked pending a real Android/Termux operator run. See [Termux guide](TERMUX.md) and [operator acceptance](OPERATOR_ACCEPTANCE.md). |
| B-22–23 | CLI and messaging adapters | CLI is the supported V1 interface. Discord/Telegram activation, setup, extras and bot commands are deferred. Legacy adapter source/config may remain for future restoration, but must not be installed, advertised, imported as a runtime dependency, or exposed through V1 commands. |
| B-24 | Web/PWA | Deferred pending explicit Owner-approved requirements. No implementation or acceptance claim. |
| B-25 | Private state, migration and recovery | Local state, locking, backup and restore have implementation/test evidence. Credentials are locally stored, not encrypted. Native ACL/permissions and recovery behavior still need operator verification. |
| B-26 | Documentation and licensing | README, public installation guides, command reference, acceptance docs, security, architecture, provider, autonomy, implementation-decision and Hermes-mapping documents have been reconciled in the current cleanup branch. A repository-wide second scan and CI/review are still required. Hermes source research is documented; no Hermes code was copied. NotX repository licensing remains an Owner decision. |

## V1 acceptance blockers

1. Resolve PR #6's 16 outstanding review threads and independently inspect any remaining findings on #10, #11, #12 and #13.
2. Run the exact candidate on a physical Android ARM64 Termux device and record the full checklist.
3. Complete native operator sessions on Windows and macOS; hosted CI alone is insufficient.
4. Complete a live hosted-provider verification with explicit Owner-approved credentials and budget.
5. Repeat local-model recovery trials and broaden model compatibility evidence; do not claim general dependency repair or automatic side-effect replay.
6. Complete the second repository-wide scan of README, CLI reference, setup, installation, roadmap, package metadata and all Markdown so deferred voice/messaging/plugins/scheduler/browser features are not presented as current V1 capabilities.
7. Run the complete integrated test suite and wheel/installed-CLI checks on the final release candidate, then obtain explicit Owner acceptance.

## Explicitly deferred from V1

Voice/STT/TTS; Discord and Telegram bot activation; executable plugin lifecycle; scheduler/recurrence; browser automation and Web/PWA; remote approvals; full desktop/computer control; dashboard/gradient branding. Legacy source files may remain as inert research/compatibility material, but these features must not appear in V1 installation, dependencies, active command help, or completion claims.

## Evidence rules

- **IMPLEMENTED** means code exists.
- **CI-TESTED** means a named GitHub workflow completed successfully on the exact cited commit.
- **LIVE-TESTED** means a real process, model or provider was exercised; fixtures are not live tests.
- **PLATFORM-VERIFIED** means an operator completed the acceptance procedure on the named native OS/device.
- **OWNER-ACCEPTED** requires explicit Project Owner approval.

Do not upgrade a status without the corresponding evidence. A successful PR matrix is not a V1 release sign-off.
