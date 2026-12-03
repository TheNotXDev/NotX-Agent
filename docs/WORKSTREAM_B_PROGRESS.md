# NotX V1 workstream progress

Evidence snapshot: 2026-12-03. Current integration candidate: PR #14, branch `fix/v1-public-install-reconciliation`. At the start of this documentation reconciliation, its head was `3a3c754a0b65c7a693eb4a50ef5c09adfa6eb050`; exact-head workflow [47051908290](https://github.com/TheNotXDev/NotX-Agent/actions/runs/47051908290) completed successfully with 9/9 jobs. Later documentation commits require a fresh exact-head workflow. This is CI evidence only, not Owner acceptance or a release declaration.

## Implemented and CI-tested foundations

| Area | Current evidence | Remaining limitation |
|---|---|---|
| CLI, setup and onboarding | Guided setup, config, diagnostics, installed wheel/CLI and setup cancellation tests. | Native installation/operator acceptance remains open. |
| Providers and model profiles | OpenAI, Anthropic, xAI, custom OpenAI-compatible and local provider configuration; saved profiles and mocked adapter tests. | Live hosted-provider check is blocked on Owner-approved credentials/model/budget. Broader local-model compatibility is not established. |
| Objective loop and tool registry | Bounded CLI tool loop, twelve built-in tool schemas, explicit dispatch, access-profile filtering and outcome journal for CLI tool rounds. | Whole-objective deadline/verification and durable gateway execution journaling remain incomplete. |
| Access and approvals | Standard, Custom and Full System profiles; tool grants/revocation; Ask/Suggest/Trusted policy; explicit high-risk approval. | Continue final adversarial review and close current review findings. |
| STOP and process supervision | Persistent STOP/resume, managed subprocess handling, Linux live evidence and Windows CI coverage. | Native operator checks remain open; Windows descendants after leader exit need verification. |
| Conversations and memory | SQLite conversation persistence, continuation, project scope, saved notes, search, explicit deletion and migrations. | Different users sharing one OS account must use separate OS accounts/private state. |
| Attachments and recovery | Attachment import/list/export, cascade deletion, backup/restore, restore schema/sidecar validation and bounded single-alternative read recovery. | Native restore/locking acceptance remains open. |
| Skills | Instruction-only local and pinned GitHub installs, list/inspect/remove, compatibility metadata and path/symlink protections. | Native Windows/Termux filesystem behavior still needs operator acceptance. |
| Dependencies and local artifacts | Allowlisted host dependency install, offline hash-checked wheel install in project venv, explicit GGUF import/remove. | General dependency repair and broad model hardware assessment are not established; decide only the bounded V1 work required. |
| Gateway and runtime | Authenticated loopback gateway and objective execution entry point. | Durable gateway objective journal/lifecycle association and whole-objective deadlines remain unfinished. |
| Documentation and packaging | Public HTTPS clone, wheel/CLI CI, V1 installation and acceptance documentation. | Re-run all integrated checks on the final post-edit candidate SHA. |

## Current integration and review status

| PR | Purpose | Status |
|---|---|---|
| #6 | Objective runtime, tool registry, approvals, STOP and provider foundation | Open/draft/unmerged; 16 review threads were reported unresolved in the last review snapshot. Revalidate each against current code and resolve valid findings. |
| #10 | Persistent conversations and interactive continuation | Open/draft/unmerged; its standalone CI passed 9/9 on the recorded head. |
| #11 | Skill-root symlink protection | Open/draft/unmerged; its standalone CI passed 9/9 on the recorded head. |
| #12 | Guided setup, journal, restore and V1 integration work | Open/draft/unmerged; its standalone CI passed 9/9 on the recorded head. |
| #13 | Remove stale commands and disable deferred messaging adapters | Open/draft/unmerged; its three documentation findings (candidate checkout, Custom write/terminal grants, and skill-inspect path) have been corrected on PR #14's working branch. The PR #13 review threads remain formally unresolved until that branch is updated/reviewed. |
| #14 | Public install, restore integrity and bounded read recovery | Open/draft/unmerged; exact-head CI passed 9/9 at the recorded pre-documentation snapshot. Run CI again after this documentation update. |

Separate PR workflows do not prove that the entire stack is integrated. The final candidate must pass one complete workflow on one exact SHA.

## V1 work remaining

1. Implement and test whole-objective deadline enforcement and meaningful completion verification, beyond verifying individual tool-round journal entries.
2. Add durable gateway execution journaling/lifecycle reporting consistent with the CLI journal and privacy rules.
3. Complete only the bounded dependency-repair behavior required by supported V1 platforms; do not introduce a universal package manager or automatic unsafe repair.
4. Expand local-model/provider compatibility and recovery tests; keep side-effect retries disabled.
5. Verify Windows descendant-process termination when the process leader exits early.
6. Revalidate and resolve all current PR #6 review threads and PR #13/#14 CodeRabbit findings; do not blindly apply outdated comments.
7. Complete native operator acceptance on Android ARM64 Termux, Windows and macOS. Hosted CI does not substitute for this.
8. Perform a live hosted-provider verification only with Owner-approved account/model and spending limit.
9. Re-run the full integrated suite, wheel build and installed CLI checks on the final exact candidate SHA.
10. Obtain explicit Project Owner acceptance before merge or release.

## Features excluded from the NotX product plan

These are not V1 features and have no implied V2/V3/V4 roadmap commitment:

- Voice, STT/TTS and speech interfaces.
- Discord/Telegram bots, messaging automation and remote approvals.
- Executable third-party plugin lifecycle.
- Scheduler, recurring tasks and background automation services.
- Browser automation, web-research automation and remote computer use.
- Desktop/computer control and advanced Android app workflows, screenshots or accessibility automation.
- Web/PWA dashboard and gradient dashboard branding.

Legacy source files may remain inert for compatibility or negative tests only. They must not be installed, activated, exposed in CLI help, described as available features, or treated as planned future work.

## Evidence rules

- **IMPLEMENTED** means code exists.
- **CI-TESTED** means a named workflow passed on the exact cited SHA.
- **LIVE-TESTED** means a real process/model/provider was exercised; fixtures do not qualify.
- **PLATFORM-VERIFIED** means an operator completed the acceptance procedure on the named native platform.
- **OWNER-ACCEPTED** requires explicit Project Owner approval.

A passing workflow does not resolve review threads, establish native compatibility, or constitute V1 release approval.
