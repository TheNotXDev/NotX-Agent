<!-- coderabbit-ai-generated:v1 -->
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:fb5ce76c3fa17d044871eae8cdc8fff61841d2eb173fcd618483ccdc5b4b956d -->


<!-- coderabbit-ai-generated-section:v1:65041f07250b60b4118370674c55ab11418f93a5a5801f31ecf375c451236fa8 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:6b149fb2b5004e927ab9624a6e9d0e4077ff25a2233ff5ba5618217854781ce9 -->

# Workstream B requirement tracker

## Current PR evidence

| PR | Implementation SHA | Standalone Tests run |
|---|---|---|
| #6 | `ee914b175764fbe6e5eb15853a7bcf7ee81d2d51` | [46968697979](https://github.com/TheNotXDev/NotX-Agent/actions/runs/46968697979) |
| #10 | `f0c0cb7e835ff36f118d6250434e713124359a4f` | [46968694297](https://github.com/TheNotXDev/NotX-Agent/actions/runs/46968694297) |
| #11 | `b1931ddfcc2abefc2fa0b9fcac767aa689f4be0f` | [46968697539](https://github.com/TheNotXDev/NotX-Agent/actions/runs/46968697539) |
| #12 | `af8e8f4f054db8edee7ac2010bc720245bada0ca` | [46970078816](https://github.com/TheNotXDev/NotX-Agent/actions/runs/46970078816) |

All four implementation revisions above passed their own nine jobs: wheel/CLI, Ubuntu 3.11–3.14, Windows 3.11/3.14 and Intel macOS 3.11/3.14. The #10 conflict was repaired without retargeting; #11 contains this exact #10 revision and #12 contains #11. The earlier standalone #10 failure was real and is no longer present. See the [current acceptance matrix](V1_ACCEPTANCE_MATRIX.md) for the product-level limits.

**FEATURE-TESTED:** process cleanup, approval serialization, standalone persistence and skill regressions; CLI round plans and verified outcomes; handler dispatch, scoped permissions, offline project wheels, pinned skill installs and local model copy/removal. **LIVE-TESTED on Linux:** model-selected read recovery and explicit local GGUF copy/removal. **BLOCKED:** hosted provider, physical Termux and native operator acceptance. **IN PROGRESS:** broader recovery, dependency replay and model compatibility. **NOT STARTED:** final terminal branding.

## Historical snapshots

The dates, heads, statuses and outstanding work below describe earlier revisions. Refer to the table above for current results.

<!-- /coderabbit-ai-generated:v1 -->

Evidence snapshot: 2026-12-03 UTC. The current documentation head is `b70579ff63d0df90ce09a6f45bf2bb8260a3c68c` on `coderabbit/comprehensive-codebase-fixes/a2ccda37`. The implementation/test evidence below is inherited from the staged audit branch and must not be interpreted as CI or physical-platform acceptance of this documentation head. <!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:66981f614f0abb53b64e76d7752acc42be9b06409112844cb0140d14ecfa0185 -->

A follow-up on this branch also addresses the manual PR #6 review, including final STOP cleanup, ADB discovery, and test validity. See the acceptance report for the final tested revision.

<!-- /coderabbit-ai-generated:v1 --> No platform has received Project Owner acceptance here.

- **IMPLEMENTED**: code exists; tests and limits are identified below.
- **CI-TESTED**: a GitHub job completed on the cited SHA. **Stacked** means PR #11 included PR #10.
- **LIVE-TESTED**: the operation ran using real processes or inference. Test doubles are identified separately.
- **PLATFORM-VERIFIED**: operator acceptance on the specified OS/device. An automated Linux session or hosted runner does not grant this status.

| IDs | Requirement | Evidence and limits |
|---|---|---|
| B-01–03 | Objective loop, registered tools, profiles, grants and approvals | IMPLEMENTED; CI-TESTED on PR #6/#11 for their published versions. LIVE-TESTED on Ubuntu with local Qwen: read a marker, use an installed skill and create a requested file after explicit approval. Tests cover denial and permission changes during approval. |
| B-04 | STOP and subprocess supervision | IMPLEMENTED. On Ubuntu, STOP during pending inference returned 130 with no accepted answer. A separate approved terminal command returned 130 and its PID was gone. Native cross-platform CI is still required on the new implementation. Detached processes and remote billing are outside the guarantee. |
| B-05–09 | Persistent history, reopen/search/delete, foreground chat, user preferences, project context, backup/integrity | IMPLEMENTED; stacked CI on #11. Local tests cover migration rollback, concurrent writers, project isolation and backup reopening. Separate NOTX_HOME directories isolate local data; project IDs do not authenticate users sharing the same directory. PR #10 has no standalone Actions run at its current SHA. |
| B-10 | Attachments, index and cleanup | IMPLEMENTED and locally tested. SQLite schema v2 stores bounded content and an index by conversation/ID; deletion cascades and backup includes the bytes. CLI import, metadata list, exclusive export and restored content verified. No attachment upload to a model. Logical deletion is not secure erasure of backups. |
| B-11, B-13 | Provider setup/verification, local compatibility | IMPLEMENTED; LIVE-TESTED with llama.cpp 8681 and Qwen2.5-0.5B-Instruct Q4_K_M on Linux x86_64. Model installation is an explicit operation outside NotX. No inference compatibility guarantee for other hardware/models. No live hosted account tested. |
| B-12 | Independent provider configurations | IMPLEMENTED and locally tested: profile save/list/use/remove, isolated snapshot credentials, offline switching, unknown-name rejection, no automatic changes on provider failure. |
| B-14 | No hidden fallback or retries | 20 loopback adapter requests: 200, 401, 402, 429 and 500 on each of four hosted adapters. Verified one request per operation, selected model, synthetic authentication and error redaction. Account-level billing and refunds cannot be verified by this test. |
| B-15–16 | STT/TTS, voice IDs, quotas, messaging voice | NOT IMPLEMENTED. No voice providers or interface contracts were exercised. |
| B-17 | Instruction skills | IMPLEMENTED. PR #11 symlink regressions CI-TESTED. Linux live skill use and POSIX destination-directory regression cover the integrated branch. Windows reparse-point and concurrent replacement behavior still need native verification on this code. |
| B-18 | Executable plugin lifecycle | NOT IMPLEMENTED. Registry plus explicitly dispatched built-ins and data-only skills exist. |
| B-19 | Scheduler, recurrence, durable execution history and cancellation | NOT IMPLEMENTED as a scheduler. Conversation messages and bounded audit events are not scheduled-task history. Active command STOP exists. |
| B-20 | Installation, diagnostics, optional components | Linux env verification ran real probes for Python, Git, curl and ffmpeg. Dependency installer tests exercise approval, denial and verification; no destructive native install/uninstall acceptance. README documents manual Windows fallback without winget. Operators remove optional packages through their original manager. No NotX uninstaller or model downloader. |
| B-21 | Termux ARM64 | PLATFORM-VERIFIED: pending. No Android target attached. Use the [operator checklist](OPERATOR_ACCEPTANCE.md). |
| B-22–23 | CLI and messaging | FEATURE-TESTED: the terminal and packaged CLI operate without a messaging dependency. Discord and Telegram setup/start and extras are deferred; legacy source and stored settings are preserved. |
| B-24 | Web/PWA | BLOCKED on exact Project Owner-approved requirements. No implementation or acceptance claim. |
| B-25 | Private state, migration and recovery | IMPLEMENTED: config and SQLite are separate; credentials are local (not encrypted). Verified owner-only POSIX database/backup permissions, locking recovery, bounded audit metadata, migration, backup restore and conversation cascade. Windows ACL policy requires operator testing. |
| B-26 | Documentation and license | Setup, profiles, conversation commands, fallback and acceptance instructions updated. Hermes source audit completed for selected modules in both supplied ZIPs; root MIT and nested licence caveat recorded. No Hermes code copied. NotX repository licensing remains an owner decision. |

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:7d8ea1ece4075ff54a0cf520c6aa96cead67fb85c3b4aa61d15ce813a85e2797 -->

See the [V1 acceptance matrix](V1_ACCEPTANCE_MATRIX.md) for verification on the current branch, the [implementation decisions](IMPLEMENTATION_DECISIONS.md) for remaining scope, and [Hermes source analysis](HERMES_SOURCE_ANALYSIS.md) for direct archive-based source findings. The V1 implementation at `c758433717e4487c79f813c3198e8a37f0a979ec` adds guided setup, local CLI tool step journaling and verified backup restore. These changes were FEATURE-TESTED on Linux (242 passed and 1 Windows-only skip per Python 3.11–3.14). Existing PRs still have independent evidence and blockers.

<!-- /coderabbit-ai-generated:v1 -->

## PR evidence

| PR | Published head | Published evidence |
|---|---|---|
| [#6](https://github.com/TheNotXDev/NotX-Agent/pull/6) | `8b62ef804623f46e1ce89fd21a24e9ceb9943523` | [9/9 jobs](https://github.com/TheNotXDev/NotX-Agent/actions/runs/46855118765). <!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:ff223fc8297c80a89dba637d8d0821974d8df4121e84f03834b1984a285920fc -->

Manual [full review finished](https://github.com/TheNotXDev/NotX-Agent/pull/6#pullrequestreview-6153709546): 4 major, 12 minor findings plus 3 test suggestions. The audit branch addresses them; the original PR head and review threads remain distinct.

<!-- /coderabbit-ai-generated:v1 --> |
| [#10](https://github.com/TheNotXDev/NotX-Agent/pull/10) | `19c3e4cb3075279a9e92771b2fd5bf55a987c777` | Standalone dispatch denied (HTTP 403); no run on this head. GitHub reports a base conflict. Included in #11 by Git ancestry. |
| [#11](https://github.com/TheNotXDev/NotX-Agent/pull/11) | `441be4c29c13522d45d81dd9db46c8dce90f2377` | [9/9 jobs](https://github.com/TheNotXDev/NotX-Agent/actions/runs/46892924748). Base is exactly the #10 head above. |

Both green matrices include package, Ubuntu 3.11–3.14, Windows 3.11/3.14 and Intel macOS 3.11/3.14. They predate the audit branch changes. Manual reviews on #8, #9, #10 and #11 were rate-limited. #5 is the earlier objective foundation; #8/#9 are an alternate storage/chat stack. Do not assume duplicate behavior means every commit is identical or close an older PR without owner approval.


<!-- /coderabbit-ai-generated:v1 -->


<!-- /coderabbit-ai-generated:v1 -->