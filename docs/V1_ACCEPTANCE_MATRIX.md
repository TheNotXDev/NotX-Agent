# NotX V1 acceptance matrix

Evidence snapshot: 2026-12-03. This matrix separates implementation evidence, CI, live testing and native operator acceptance. CI status must be taken from the latest PR #15 workflow for its exact current head; PR #12's earlier 9/9 result does not transfer to this integration branch.

| ID | Area | Status | Evidence and remaining limit |
|---|---|---|---|
| 01 | CLI, packaging and guided setup | IMPLEMENTED; REVIEW FIX ADDED | Guided setup, CLI and diagnostics are implemented. A custom setuptools build hook excludes the deferred Discord/Telegram source adapters from wheels while retaining source-tree compatibility tests; a packaging regression test builds and inspects the wheel, installs it into an isolated target, and invokes the installed CLI. Exact-head CI and native installs remain pending. |
| 02 | Provider adapters and profiles | IMPLEMENTED; BASE CI-TESTED | OpenAI, Anthropic, xAI, custom OpenAI-compatible and local configuration; saved profiles and mocked adapter tests. Hosted live verification is blocked on Owner-approved account/model/budget. |
| 03 | Objective planning and tool loop | IMPLEMENTED; BASE CI-TESTED | Bounded 6-round/12-call loop, schema filtering, explicit dispatch, structured tool errors and read-only verification instructions. This does not prove arbitrary semantic goals. |
| 04 | Whole-objective deadline | IMPLEMENTED; INTEGRATION TEST PENDING | 300-second monotonic objective budget is present on the PR #12 base. Integration adds provider request timeout capped by remaining budget; the new test must pass on this branch. |
| 05 | Completion verification and execution journal | IMPLEMENTED; BASE CI-TESTED | Ordered tool steps are persisted before dispatch and verified against recorded outcomes. Optional operator-specified SHA-256 text condition verifies one explicit final file condition; it is not universal semantic verification. Gateway objectives have durable lifecycle records on the PR #12 base. |
| 06 | Tool registry and permissions | IMPLEMENTED; BASE CI-TESTED | Twelve built-in schemas, handler registry, Standard/Custom/Full profiles, per-tool grants and explicit dispatch. |
| 07 | Approval policy | IMPLEMENTED; BASE CI-TESTED | Ask/Suggest/Trusted policies, exact high-risk approval, bounded reminders, serialized prompt handling, and revocation checks. A concurrent request that cannot acquire the prompt lock fails closed. |
| 08 | Emergency STOP and process supervision | IMPLEMENTED; BASE CI-TESTED | Persistent STOP/resume, POSIX process groups, bounded output capture, Windows suspended-start Job Object containment and descendant termination, plus bounded Windows cross-process storage-lock retry. Native platform operator acceptance remains pending. |
| 09 | Conversations and attachments | IMPLEMENTED; CI-TESTED ON PR #15 | SQLite continuation, project isolation, search, explicit deletion, attachments, backup/restore, tool-step persistence and restore validation, including canonical CHECK-constraint comparison before publishing a restored database. Storage status reports database size, free disk space and conversation/message/attachment/tool-step counts. A regression test verifies attachment and tool-step cascade deletion. Check latest PR #15 workflow for the current exact HEAD. Different human users sharing one OS account are not isolated; use separate OS accounts/private state directories. |
| 10 | Skills | IMPLEMENTED; BASE CI-TESTED | Local and pinned GitHub instruction-only SKILL.md install, compatibility metadata, inspect/remove and symlink/path protections. Downloaded code is never executed. |
| 11 | Dependency and project environment handling | IMPLEMENTED WITHIN V1 SCOPE | Allowlisted host dependency checks/install and hash-verified offline wheel installation into a project virtual environment. A universal package manager, network resolver and arbitrary automatic repair are intentionally excluded. |
| 12 | Local model files | IMPLEMENTED; BASE CI-TESTED | Explicit GGUF import/remove with digest and operator-supplied license reference. NotX does not download weights or launch an inference server. |
| 13 | Local inference compatibility | PARTIAL / LIVE-TESTED NARROWLY | One llama.cpp/Qwen CPU configuration was exercised. Compatibility across other local servers, models, formats and devices is not established. |
| 14 | Local API gateway | IMPLEMENTED ON PR #12 BASE; INTEGRATION TEST PENDING | Authenticated loopback gateway, bounded request size/concurrency, objective execution and durable journal lifecycle. It is not hardened for public internet deployment. |
| 15 | Android ADB and Termux | IMPLEMENTED NARROWLY; PLATFORM BLOCKED | Authorized device listing, basic device info, approved taps, restricted text and allowlisted key events. Physical Android ARM64 Termux is the primary real-device acceptance target; no device acceptance run exists. |
| 16 | Excluded interfaces | NEGATIVE-SCOPE CHECK | Voice/STT/TTS, graphical desktop/Web/PWA UI, Discord/Telegram bots, executable plugins, scheduler, browser/computer use, remote approvals, autonomous self-improvement/self-modifying code and advanced phone automation are excluded from V1. |
| 17 | Integrated regression and packaging | PENDING EXACT-HEAD CI | The review-fix commits add wheel-content/installed-CLI coverage, SQLite CHECK-constraint restore tests, and deterministic Windows lock contention/timeout tests. Re-run the complete workflow on the final exact PR #15 HEAD; see [PR #15 checks](https://github.com/TheNotXDev/NotX-Agent/pull/15/checks). |
| 18 | Native operator acceptance | BLOCKED | Separate native Windows, macOS, Linux and Android ARM64 Termux sessions are still required. Hosted CI is not native operator acceptance. |

## V1 completion blockers

1. Keep the full integrated CI, compile, pytest, wheel build and installed CLI checks green on the exact current PR #15 HEAD. Any new commit invalidates the previous exact-head result.
2. Revalidate all 16 unresolved PR #6 review threads against the integrated source. Resolve only findings proven fixed or invalid; pay special attention to process-tree tests.
3. Recheck the three PR #13 documentation findings against the integration branch. The candidate checkout, Custom write/terminal grants and skill-inspect path have been corrected, but original review threads remain formally unresolved.
4. Run native operator acceptance on Windows, macOS and Linux.
5. Run physical Android ARM64 Termux acceptance, including installation, storage locking, ADB and STOP.
6. Expand local-model compatibility evidence across supported servers and response formats without automatic side-effect replay.
7. Perform hosted-provider verification only with explicit Project Owner approval of account, model and spending limit.
8. Obtain explicit Project Owner acceptance before any merge or release.

## Features excluded from the NotX product plan

These are not V1 features and have no implied V2/V3/V4 roadmap commitment:

- Voice, speech-to-text and text-to-speech.
- Discord/Telegram bots, messaging automation and remote approvals.
- Executable third-party plugin lifecycle.
- Scheduler, recurring tasks and background automation services.
- Browser automation, web research automation and remote computer use.
- Desktop/computer control and advanced Android app workflows, screenshots or accessibility automation.
- Graphical desktop UI, Web/PWA dashboard and gradient dashboard branding.
- Autonomous self-improvement and self-modifying code.

Legacy source files may remain inert for compatibility or negative tests only. They must not be installed, activated, exposed in CLI help, described as available features, or treated as planned future work.

## Evidence definitions

- **IMPLEMENTED** — code exists.
- **BASE CI-TESTED** — the named workflow passed on an earlier exact SHA; this does not prove the integration branch.
- **CI-TESTED** — the named workflow passed on the exact cited candidate SHA.
- **LIVE-TESTED** — a real process/model/provider was exercised; fixtures do not qualify.
- **PLATFORM-VERIFIED** — an operator completed the acceptance procedure on the named native platform.
- **OWNER-ACCEPTED** — the Project Owner explicitly approved the final candidate.

A passing workflow does not resolve review threads, establish native compatibility, or constitute V1 release approval.
