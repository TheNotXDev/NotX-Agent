<!-- coderabbit-ai-generated:v1 -->
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:21a00a08021c19506c736a3e8021540a8844c2297ac8cc30c0c6dc81d72f142b -->


# NotX V1 implementation decisions

Baseline: current V1 candidate work is tracked through the open PR stack (#6, #10, #11, #12) and the repository-cleanup PR (#13). Re-fetch exact PR heads and CI before making status claims. PR #10's previous base conflict was repaired; do not repeat the old conflict diagnosis. Preserve all PRs and do not merge or retarget without Owner approval.

| Area | Decision and rejected alternative | Evidence target |
|---|---|---|
| Core and permissions (V1-04–06, 10–11) | Preserve the bounded objective loop and existing access checks. The CLI execution journal now persists ordered tool identities before dispatch and records observed outcomes without raw arguments or tool output. Do not auto-replay side effects after a crash. Treat nonzero command exits as failures and use bounded ordinary-error recovery only where safe. A model answer is distinct from journal evidence: persisted tool outcomes cannot prove arbitrary semantic goals. Do not expand automatic execution permissions. | Test durable ordering, persistence failure, interrupted steps, recovery, and deletion. |
| Setup (V1-01–03, 07–08) | Use the implemented standard-library selection layer: POSIX cbreak and Windows console keys, with numbered/text fallback. A selector restores the terminal before masked entry. Cancel before writing, restart after validation failure, and preserve standalone installation and model verification so setup does not make paid calls or download models. Avoid a mandatory terminal library and platform-specific wheels. | Exercise fallback, PTY arrows, Escape, saved config and live local verification. |
| Scope (V1-14) | Discord and Telegram are disabled, unavailable from V1 CLI/setup, and have no active optional dependencies. Their legacy adapter files are inert and fail closed. Keep the existing permission-gated ADB support unchanged; broader Android app control is not part of V1. | CLI help and fresh wheel without optional integration packages. |
| Hermes (P0 research) | The supplied large source-tree ZIP and small root-file ZIP are complementary (28,214 + 79 files after stripping roots; zero path overlap; both CRC-valid). Root MIT licence is confirmed in the small archive; nested skills/plugins have separate licences. First-pass source modules and line ranges are recorded in `HERMES_SOURCE_ANALYSIS.md`. No code copied in this research commit; pattern adoption is preferred. Any future copied code requires per-file licence review and attribution. ZIPs have no `.git`, so exact source revision remains unverified. | `HERMES_SOURCE_ANALYSIS.md`; source files and line ranges directly inspected. |
| Platform and branding (V1-12–13, 16) | Operator acceptance requires real target systems. Defer the gradient dashboard until the core acceptance gate is met. Keep existing plain output and no new runtime dependencies. | CI and physical-device evidence tracked separately. |

For system installs and remote skill downloads, this deliberately tightens the old routine approval contract: Always Approval may no longer preauthorize those actions. Local skill installation and the established workspace write policy are unchanged. A verified backup can only be restored into an empty state, via a staged SQLite copy and no-replace publish.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:698302d5c2366905e94ad8fef7c1f8eaa3ad66f38c50d30b9b085072ae9fcd95 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:1beb32a6e93ec3b43d66cd054d38020386e05d80556277a01c6ec3e8835cb4db -->

## Current runtime decisions

Use one 300-second monotonic budget for provider polling, approval polling, managed processes and result acceptance. OS calls, storage locks and process cleanup may delay return. A timeout does not latch STOP or authorize a retry. An optional operator-specified final text check consumes one tool call and uses the current read permission. A successful check covers only that file condition.

Project installs check declared requirements offline. A failed check is recoverable by explicitly installing compatible local wheels and repeating verification; it never triggers command replay or a network resolver.

## Prior candidate decisions and open items as of `280b990`

<!-- /coderabbit-ai-generated:v1 -->

- Persist the complete ordered list of tool identities for each CLI round before executing it. Verify the reported outcomes against the database. Store no raw parameters or tool output in the execution journal. Do not replay side effects after a crash.
- Keep access profiles as permission ceilings. Scope optional Trusted mode to reading/listing in one existing workspace. Suggest suppresses tool execution and Ask requests approval. Bind the built-in handler to its existing schema; no executable plugin discovery.
- Recover from a failed local read only when the original objective names an alternative. Restrict the correction round to that read. Report verified contents rather than a model paraphrase. No automatic fallback account, hosted retry or command replay.
- Install operator-supplied, hash-checked offline wheels only in the project venv with approval, then repeat the package probe. Import GGUF copies explicitly after a hash, license reference and disk-space check; do not launch a server or fetch weights. A license reference is operator input, not license verification.
- Keep instruction-only skills backward-compatible. Offer an explicit full Git commit pin and compatibility metadata; unpinned installs remain possible. Disk-pressure cleanup only suggests old conversations; it never deletes them.

See the [operator commands](V1_LOCAL_OPERATIONS.md). Whole-objective deadlines, general dependency repair/resolution, FTS, and broad model hardware assessment remain unfinished. Web/PWA requires owner-approved requirements.

<!-- /coderabbit-ai-generated:v1 -->


<!-- /coderabbit-ai-generated:v1 -->