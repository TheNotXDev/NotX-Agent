# NotX V1 workstream progress

Evidence snapshot: 2026-12-03. Integration branch: `integration/v1-final-candidate`, created from the latest PR #12 head `c44e1c648c0e6f40ac857ffb0aac07a6b060a814`. PR #14 was not a safe integration base: it had diverged from the latest PR #13 and omitted four newer PR #12 commits, including objective deadline, gateway journaling and Windows Job Object supervision. The integration branch selectively ports PR #14 workspace and restore hardening while preserving those PR #12 capabilities.

**Integrated CI:** PR #15 workflow [47151501962](https://github.com/TheNotXDev/NotX-Agent/actions/runs/47151501962) passed 9/9 on SHA `a0f39e0df22610c16ef79e077c2740a10428541d`. Check [PR #15 checks](https://github.com/TheNotXDev/NotX-Agent/pull/15/checks) for the current exact HEAD; any later commit requires a new successful workflow.

## Feature status

| Area | Status | Evidence and remaining limit |
|---|---|---|
| CLI, packaging and guided setup | IMPLEMENTED; base CI-tested | Guided setup, provider/config management, diagnostics, wheel build and installed CLI checks. Re-run on this integration branch; native installation remains pending. |
| Provider adapters and profiles | IMPLEMENTED; CI-tested on base | OpenAI, Anthropic, xAI, custom OpenAI-compatible and local configurations; saved profiles and mocked adapter tests. Hosted live verification requires Owner-approved credentials/model/budget. |
| Objective loop and planning | IMPLEMENTED; integration test pending | Bounded 6-round/12-call tool loop, registered schemas, explicit dispatch, structured errors, STOP checks and read-only verification guidance. |
| Whole-objective deadline | IMPLEMENTED on PR #12 base; integration test pending | 300-second objective deadline is enforced between operations and by managed subprocesses. New change caps in-flight provider requests to the remaining objective budget. |
| Completion verification | IMPLEMENTED with a bounded guarantee | Durable tool-step outcomes are compared with the saved journal. Optional operator-specified SHA-256 text condition provides an explicit final-state check. This does not claim arbitrary semantic verification of every objective. |
| Tool registry and access | IMPLEMENTED; base CI-tested | Twelve built-in tool schemas, shared metadata registry, explicit dispatcher, Standard/Custom/Full profiles and per-tool grants. |
| Approvals | IMPLEMENTED; base CI-tested | Routine Ask/Suggest/Trusted policy, exact high-risk approval, bounded reminders, revocation checks and serialized prompt handling. Concurrent approval attempts that cannot acquire the prompt lock fail closed. |
| Emergency STOP and process supervision | IMPLEMENTED; base CI-tested | Persistent STOP/resume, POSIX process groups, bounded capture, and Windows Job Object containment before child execution, plus bounded Windows cross-process storage-lock retry. Native OS acceptance remains required. |
| Conversations and attachments | IMPLEMENTED; PR #15 CI-TESTED | SQLite persistence, continuation, project scope, search, explicit deletion, attachment import/list/export, backup/restore, migrations and recorded tool steps. Restore validation and workspace path-race hardening are ported. Storage monitoring reports DB size, free disk, conversations, messages, attachments and tool steps; regression coverage verifies attachment/tool-step cascade deletion. Different human users sharing one OS account are not isolated; use separate OS accounts/private state directories. |
| Skills | IMPLEMENTED; base CI-tested | Local and pinned GitHub instruction-only SKILL.md installation, compatibility metadata, inspection/removal and symlink/path protections. Skill code is not executed. |
| Dependencies | IMPLEMENTED within bounded V1 scope | Allowlisted host dependencies and hash-verified offline wheel installation into a project virtual environment. A universal package manager or arbitrary automatic repair is not a V1 requirement. |
| Local model files | IMPLEMENTED; base CI-tested | Explicit local GGUF import/removal with digest/license metadata. NotX does not download weights or promise universal model/hardware compatibility. |
| Local inference | LIVE-TESTED narrowly | One local llama.cpp/Qwen CPU configuration was exercised. Broader model formats, servers and device/hardware compatibility remain unverified. |
| Gateway | IMPLEMENTED on PR #12 base; integration test pending | Authenticated loopback HTTP endpoint, bounded request/body/concurrency limits, objective runtime, durable journal marker and terminal lifecycle status. Not hardened for public internet. |
| Android ADB | IMPLEMENTED narrowly; native acceptance pending | Authorized device listing, basic device info and approved taps/restricted text/allowlisted keys. No full phone automation. Physical Android ARM64 Termux is the primary real-device acceptance target and is not yet verified. |
| Documentation and product boundary | PORTED; integration review pending | Public HTTPS installation guidance, native acceptance checklist, scope exclusions and V1 matrix. Check all candidate SHA references before sign-off. |

## Pull request and review status

| PR | Current state | Notes |
|---|---|---|
| #4 | Open, non-draft | Foundational terminal runtime/optional Discord interface, based on `main`. It is part of the stacked history; do not merge independently of its dependent work. |
| #5 | Open, non-draft | Guarded tools, approvals, skills, ADB and early messaging support, based on PR #4. Later V1 scope cleanup disables messaging adapters. |
| #6 | Open, draft, unmerged | Objective runtime, tool registry, approvals, STOP and provider foundation. Standalone workflow on `ee914b175764fbe6e5eb15853a7bcf7ee81d2d51`: [46968697979](https://github.com/TheNotXDev/NotX-Agent/actions/runs/46968697979), 9/9. Sixteen review threads remain formally unresolved; revalidate against PR #15. |
| #8 | Open, draft, superseded | Early conversation storage foundation. Its relevant functionality is superseded by the newer PR #10 persistence implementation. Do not merge independently. |
| #9 | Open, draft, superseded | Early interactive chat/history integration based on PR #8. Superseded by PR #10; no separate merge is needed for V1. |
| #10 | Open, draft, unmerged | Persistent conversations and interactive continuation, based on PR #6. Standalone workflow on `f0c0cb7e835ff36f118d6250434e713124359a4f`: [46968694297](https://github.com/TheNotXDev/NotX-Agent/actions/runs/46968694297), 9/9. |
| #11 | Open, draft, unmerged | Skill-root symlink protection, based on PR #10. Standalone workflow on `b1931ddfcc2abefc2fa0b9fcac767aa689f4be0f`: [46968697539](https://github.com/TheNotXDev/NotX-Agent/actions/runs/46968697539), 9/9. |
| #12 | Open, draft, unmerged | Guided setup, objective deadline, explicit final text condition, execution journal, Windows Job Object supervision and restore work. Head `c44e1c648c0e6f40ac857ffb0aac07a6b060a814`; [47132001748](https://github.com/TheNotXDev/NotX-Agent/actions/runs/47132001748), 9/9. |
| #13 | Open, draft, unmerged | Documentation cleanup and disabled messaging adapters. Its three documentation findings are corrected on PR #15; original review threads remain formally unresolved. Standalone workflow [47051808995](https://github.com/TheNotXDev/NotX-Agent/actions/runs/47051808995), 9/9. |
| #14 | Open, draft, stale integration branch | Head `d9a6803d3ff6cfc3160a02760ed171e40c534f99` diverged from current PR #13 and omitted newer PR #12 runtime work. Its workspace and restore hardening have been selectively ported to PR #15. |
| #15 | Open, draft, integration candidate | Based on latest PR #12 head. Exact-head workflow [47151501962](https://github.com/TheNotXDev/NotX-Agent/actions/runs/47151501962) passed 9/9 on SHA `a0f39e0df22610c16ef79e077c2740a10428541d`. Check latest PR checks after any new commit. |

PR #15 is the current integration candidate. PR #8 and #9 are superseded by PR #10; keep them open only until the Project Owner decides whether to close them. Do not merge any stacked PR independently.

## Remaining V1 gates

1. Keep the full integrated CI, package build and installed CLI checks green on the exact current PR #15 HEAD; any later commit requires a new exact-head run.
2. Review the combined PR #12 objective deadline, gateway journal, Windows Job Object supervision and PR #14 restore/workspace hardening together.
3. Revalidate all 16 PR #6 review threads against current code. Pay particular attention to the Windows descendant-exit tests and readiness evidence; do not resolve comments based only on the old branch.
4. Recheck all three PR #13 documentation findings on the integrated branch and verify there are no stale checkout instructions or incorrect CLI examples.
5. Run native operator acceptance on Windows, macOS and Linux; hosted CI is not a substitute.
6. Run physical Android ARM64 Termux acceptance, including install, storage locking, ADB availability and STOP behavior.
7. Expand local-model compatibility tests across supported response formats and local servers. Keep side-effect retries disabled.
8. Run hosted-provider verification only with the Project Owner's explicit account, model and spending-limit approval.
9. Obtain explicit Project Owner acceptance before any merge or release.

## Features excluded from the NotX product plan

These are not V1 features and have no implied V2/V3/V4 roadmap commitment:

- Voice, STT/TTS and speech interfaces.
- Discord/Telegram bots, messaging automation and remote approvals.
- Executable third-party plugin lifecycle.
- Scheduler, recurring tasks and background automation services.
- Browser automation, web-research automation and remote computer use.
- Desktop/computer control and advanced Android app workflows, screenshots or accessibility automation.
- Graphical desktop UI, Web/PWA dashboard and gradient dashboard branding.
- Autonomous self-improvement and self-modifying code.

Legacy source files may remain inert for compatibility or negative tests only. They must not be installed, activated, exposed in CLI help, described as available features, or treated as planned future work.

## Evidence rules

- **IMPLEMENTED** means code exists.
- **CI-TESTED** means a named workflow passed on the exact cited SHA.
- **LIVE-TESTED** means a real process/model/provider was exercised; fixtures do not qualify.
- **PLATFORM-VERIFIED** means an operator completed the acceptance procedure on the named native platform.
- **OWNER-ACCEPTED** requires explicit Project Owner approval.

A passing workflow does not resolve review threads, establish native compatibility, or constitute V1 release approval.
