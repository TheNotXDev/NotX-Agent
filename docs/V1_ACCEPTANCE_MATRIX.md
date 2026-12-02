<!-- coderabbit-ai-generated:v1 -->

# NotX V1 acceptance matrix

Implementation/test evidence recorded by the audit branch at `c758433717e4487c79f813c3198e8a37f0a979ec`. The documentation has since received research and evidence updates. The exact PR head `dccc4a2fb99bb54de178db0d8eff99f2f3460a2a` passed GitHub Actions run `46961984034` (9/9 jobs: package, Ubuntu, Windows and macOS CI matrix). This is a staged V1 candidate, not a release. PASS below applies only to the scope explicitly described. CI is not equivalent to native operator acceptance or Android/Termux device evidence.

| ID | Acceptance criterion | Result | Evidence or missing requirement |
|---|---|---|---|
| V1-01 | Fresh install and setup without config editing | PASS | Clean Linux wheel installation and both actual launchers. Numbered setup persists valid configuration; Linux PTY test exercised Up/Down, Enter, Escape, terminal recovery and cancellation without writes. In-wizard optional package/skill installation is not implemented. |
| V1-02 | Actual provider connectivity | BLOCKED | Local model request succeeded. No owner-approved hosted model/credential with an approved budget; hosted wire tests use synthetic fixtures. |
| V1-03 | Local model configuration | PASS | Actual llama.cpp 8681/Qwen2.5-0.5B-Instruct Q4_K_M on x86_64 Linux. NotX did not download or install the model. Automated compatibility and artifact lifecycle are unfinished. |
| V1-04 | Real objective understood and planned | FAIL | Local inference chose real tools and completed specimen objectives. No durable pre-execution plan or explicit verification stage yet; the execution journal records attempted steps, not a plan. |
| V1-05 | Correct tool selection and execution | PASS | Live model selected workspace read, installed instruction skill and approved file creation, with observed bytes and completed events. Handler-driven registry migration and a dedicated editing tool are unfinished. |
| V1-06 | Approval enforcement for protected actions | PASS | Live PTY approval gate prevented creation before confirmation. Unit and integration tests cover explicit approval, denial, STOP, permission revocation and private-state boundaries. Host installs and Git skill downloads now always prompt; scoped Suggest/Ask/Trusted policy is unfinished. |
| V1-07 | Python dependency detection and installation | FAIL | Existing Python/tool probe, allowlisted host installer, approval and verification tests passed. Project/venv package install and retry integration is absent; no real host package install was run on Termux, Windows or macOS. |
| V1-08 | Skill discovery, installation and use | PASS | Real local skill install/read by Qwen, plus symlink and escape regressions. Instruction-only; metadata/compatibility and immutable source pinning remain unfinished. |
| V1-09 | Persistent conversation continuation | PASS | Reopen preserves order and isolates projects; SQLite journal records attempts and cascades deletion; backup restore verified into empty state. No automatic replay or deletion. Gateway has no durable journal association; FTS and storage-pressure suggestions are unfinished. |
| V1-10 | Emergency STOP during an active subprocess | PASS | Actual Linux terminal command returned 130 and its child PID disappeared; STOP during a local inference request also returned 130 without an accepted answer. New Windows/macOS native STOP verification is pending. |
| V1-11 | Error detection, recovery and truthful reporting | FAIL | Independent integration test used a real exit-7 subprocess, then a real workspace read under a scripted provider, with failed/completed outcomes. <!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:702a9535da3d888f7d9a1692025a1a98fb1143ed3aeb6b62eaab2fb2c0c4e57d -->

Both live recovery trials failed: Qwen stopped after the induced missing-file error on the first and skipped the intended first step on the second.

<!-- /coderabbit-ai-generated:v1 --> Model-supplied prose remains distinct from observed steps. |
| V1-12 | Android ARM64 Termux on actual hardware | BLOCKED | No physical Android ARM64 device attached. |
| V1-13 | Native Windows, Linux and macOS install/runtime | BLOCKED | Actual Linux x86_64 runtime passed. Exact PR #12 head passed Windows and macOS CI jobs (Python 3.11 and 3.14) plus Ubuntu CI. Native interactive/operator acceptance on Windows and macOS is still not performed; CI does not prove all host-specific behavior. |
| V1-14 | Voice and Discord absent from active V1 | PASS | No voice implementation or dependencies present; Discord and Telegram CLI routes and install extras were removed. Legacy source and config are preserved. Fresh wheel CLI check ran without messaging extras. |
| V1-15 | Regression tests and docs updated | PASS | Real pytest on Ubuntu: **242 passed, zero failures, 1 Windows-only skip per Python 3.11, 3.12, 3.13, 3.14**; compile and wheel checks passed each. Standalone #10's Linux suite still has one stale probe failure; it is absent in the #11-based candidate. |
| V1-16 | Terminal UI and branding | NOT TESTED | Plain guided menus and tagline exist. Dashboard and gradient remain NOT STARTED until the core acceptance gate. |

## Remaining prerequisites

- **FEATURE-TESTED (research deliverable only):** the two supplied Hermes ZIPs were CRC-verified, found complementary with zero path overlap, and selected source modules were inspected directly. See `HERMES_SOURCE_ANALYSIS.md`. No Hermes code has been copied. ZIP commit provenance remains unverified because there is no `.git` directory. The supplied research PDF is a separate 1 Dec 2026 pinned-source report, not a substitute for the ZIP source audit.
- **BLOCKED:** an approved hosted provider test account; native Windows, macOS and Android ARM64 Termux targets; owner-approved Web/PWA requirements.
- **IN PROGRESS:** durable plan state, loop deadline, execution reporting, safe permission policies, registry migration, project venv/package workflow, verified recovery across model variants, revised skill metadata and trust, and local model lifecycle. See [decisions](IMPLEMENTATION_DECISIONS.md) and [source analysis](HERMES_SOURCE_ANALYSIS.md).
- **NOT STARTED or deferred:** terminal branding until the core passes; voice; Discord/Telegram activation; browser automation, remote approvals and broader app integrations.

For native verification use the [operator checklist](OPERATOR_ACCEPTANCE.md). Do not share credentials or trace logs containing private prompts.
