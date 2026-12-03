<!-- coderabbit-ai-generated:v1 -->

# NotX V1 acceptance matrix

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:2393a41f902ba5fb3d9e254983d64bbd4a57ed7dcd096dd976c359b739fe373b -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:c2f18dd25cd77ce97f3523f45da7e213e14fbf116db87597ef6927e64a8ad358 -->

Implementation revision `636bf638eb09a6e40f33c4bb82fa62e5e46c7f55`: [standalone nine-job CI](https://github.com/TheNotXDev/NotX-Agent/actions/runs/47051352706). On Ubuntu, each of Python 3.11–3.14 ran 274 tests successfully with five Windows-only skips; the narrower boundary review ran 68 tests successfully with three Windows-only skips. The wheel and both installed CLI entry points passed. The exact limits are in the [remaining-work tracker](WORKSTREAM_B_PROGRESS.md). No native operator or owner acceptance is implied.

| ID | Result | Evidence and scope |
|---|---|---|
| 01 Install and guided setup | CI-TESTED | Isolated wheel and installed CLI checks; numbered setup and cancellation tests. Prior Linux terminal evidence includes arrow keys and masked entry. |
| 02 Hosted connectivity | BLOCKED | No approved hosted account/model and spending budget. Adapter fixtures do not meet this gate. |
| 03 Local configuration | LIVE-TESTED | Real CPU inference with llama.cpp and Qwen2.5-0.5B-Instruct Q4_K_M. Offline GGUF import/remove tested; no automatic download or hardware recommendation. |
| 04 Objective planning | CI-TESTED | The CLI stores the ordered tools for the round before dispatch and verifies persisted outcomes at completion. Local model chose two workspace reads. No independent proof of broad semantic goals or durable gateway plan. |
| 05 Tool execution | CI-TESTED | Twelve schemas dispatch through handlers after permission checks. Workspace create verifies bytes; a nonzero command exit is failure. |
| 06 Approval | CI-TESTED | Regression suite covers denied, revoked, and interrupted work; explicit Ask/Suggest/Trusted choices restrict objective tools. Trusted read scope cannot grant a missing access permission. |
| 07 Project dependencies | CI-TESTED | Real project venv creation, pip installation and repeat metadata probe. Rejection and digest mismatch cause no project installation. No general resolver or automatic replay of a failed user command. |
| 08 Skills | CI-TESTED | Real pinned Git fixture, instruction validation, OS/Python checks, local read and install/remove. Windows junction and directory-sharing tests. Prior Linux Qwen run used an installed skill. |
| 09 Conversation continuation | CI-TESTED | Tests cover continuation, project isolation, atomic migration, attachments, search, cascade deletion, backup and restore into empty state. Search uses escaped substring matching. No automatic deletion. |
| 10 STOP | CI-TESTED | Active POSIX groups and Windows child trees tested; Ctrl-C and timeout regressions. Previously detached processes outside supervision are not covered. |
| 11 Recovery | LIVE-TESTED | Live local inference first failed reading first.txt and then read fallback.txt. The final report contained the observed fallback contents. One correction; no automatic side-effect retries or paid-model retry. |
| 12 Physical Android ARM64 Termux | BLOCKED | No physical device was available. |
| 13 Native operator acceptance | BLOCKED | Ubuntu sandbox with real processes and terminal. Hosted Windows/Intel macOS test execution is automated evidence only. |
| 14 Deferred interfaces | CI-TESTED | Voice absent; Discord/Telegram have no active V1 CLI route or wheel extra. Legacy sources retained. |
| 15 Regression coverage and docs | CI-TESTED | Actual pytest, source compilation and isolated wheel checks. See the runs below for skips per OS. |
| 16 Dashboard/branding | DEFERRED | Intentionally deferred until core acceptance. |



<!-- /coderabbit-ai-generated:v1 -->| PR | Implementation SHA | Standalone Tests run |
|---|---|---|
| #6 | `ee914b175764fbe6e5eb15853a7bcf7ee81d2d51` | [46968697979](https://github.com/TheNotXDev/NotX-Agent/actions/runs/46968697979) |
| #10 | `f0c0cb7e835ff36f118d6250434e713124359a4f` | [46968694297](https://github.com/TheNotXDev/NotX-Agent/actions/runs/46968694297) |
| #11 | `b1931ddfcc2abefc2fa0b9fcac767aa689f4be0f` | [46968697539](https://github.com/TheNotXDev/NotX-Agent/actions/runs/46968697539) |
| #12 | `280b990cdb2fa77664183eb1eff9d100c615f869` | [46970989563](https://github.com/TheNotXDev/NotX-Agent/actions/runs/46970989563) |



<!-- /coderabbit-ai-generated:v1 -->## Remaining prerequisites

- **FEATURE-TESTED (research deliverable only):** the two supplied Hermes ZIPs were CRC-verified, found complementary with zero path overlap, and selected source modules were inspected directly. See `HERMES_SOURCE_ANALYSIS.md`. No Hermes code has been copied. ZIP commit provenance remains unverified because there is no `.git` directory. The supplied research PDF is a separate 1 Dec 2026 pinned-source report, not a substitute for the ZIP source audit.
- **BLOCKED:** an approved hosted provider test account; native Windows, macOS and Android ARM64 Termux targets; owner-approved Web/PWA requirements.
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:a6d8ebdce2d7490d85d13460ae1ef57ec72f6db041ac5a1ae27daa806840eb0d -->

- **IN PROGRESS:** whole-objective deadlines, broader model recovery, general dependency repair, local-model compatibility checks, and native acceptance. See [implementation decisions](IMPLEMENTATION_DECISIONS.md).

<!-- /coderabbit-ai-generated:v1 -->
- **NOT STARTED or deferred:** terminal branding until the core passes; voice; Discord/Telegram activation; browser automation, remote approvals and broader app integrations.

For native verification use the [operator checklist](OPERATOR_ACCEPTANCE.md). Do not share credentials or trace logs containing private prompts.
