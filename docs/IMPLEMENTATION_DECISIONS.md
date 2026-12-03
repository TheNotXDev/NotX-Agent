<!-- coderabbit-ai-generated:v1 -->
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:21a00a08021c19506c736a3e8021540a8844c2297ac8cc30c0c6dc81d72f142b -->


# NotX V1 implementation decisions

Baseline: audit branch at 532025c2d5783e6172e54cfa5c9a9225cb940f68. The branch contains PR #11 and its #10 base, plus integrated fixes from #6. PR #10's branch remains separate and has a base conflict with #6. Reuse the audit branch and preserve the original PRs.

| Area | Decision and rejected alternative | Evidence target |
|---|---|---|
| Core and permissions (V1-04–06, 10–11) | Preserve the bounded loop and existing access checks. Add a CLI execution journal in SQLite using only tool identity and outcome; never write arguments or raw tool output. Commit a pending step before dispatch and do not auto-replay work after a crash. Treat a nonzero command exit as failure, preserving recovery through ordinary tool errors. A model answer is distinct from the journal, which can verify process results but cannot prove arbitrary semantic outcomes. Do not expand automatic execution permissions. | Test durable ordering, persistence failure, interrupted steps, recovery, and deletion. |
| Setup (V1-01–03, 07–08) | Add a standard library selection layer: POSIX cbreak and Windows console keys, with numbered/text fallback. A selector restores the terminal before masked entry. Cancel before writing, restart after validation failure, and preserve standalone installation and model verification so setup does not make paid calls or download models. Avoid a mandatory terminal library and platform-specific wheels. | Exercise fallback, PTY arrows, Escape, saved config and live local verification. |
| Scope (V1-14) | Withdraw Discord and Telegram from the active V1 CLI and optional dependencies while preserving legacy source and config. Leave the existing permission-gated ADB support unchanged; broader app control is outside the NotX product plan. Legacy bot source remains inert for compatibility only; do not add a hidden runtime switch or plan future activation. Voice/speech, graphical UI, messaging automation and autonomous self-improvement/self-modifying code are excluded from V1. | CLI help and fresh wheel without optional integration packages. |
| Hermes (P0 research) | The supplied large source-tree ZIP and small root-file ZIP are complementary (28,214 + 79 files after stripping roots; zero path overlap; both CRC-valid). Root MIT licence is confirmed in the small archive; nested skills/plugins have separate licences. First-pass source modules and line ranges are recorded in `HERMES_SOURCE_ANALYSIS.md`. No code copied in this research commit; pattern adoption is preferred. Any future copied code requires per-file licence review and attribution. ZIPs have no `.git`, so exact source revision remains unverified. | `HERMES_SOURCE_ANALYSIS.md`; source files and line ranges directly inspected. |
| Platform and branding (V1-12–13, 16) | Operator acceptance requires real target systems. Web/PWA and gradient dashboard branding are outside the NotX product plan. Keep the CLI interface and avoid new runtime dependencies for presentation. | CI and physical-device evidence tracked separately. |

For system installs and remote skill downloads, this deliberately tightens the old routine approval contract: Always Approval may no longer preauthorize those actions. Local skill installation and the established workspace write policy are unchanged. A verified backup can only be restored into an empty state, via a staged SQLite copy and no-replace publish.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:698302d5c2366905e94ad8fef7c1f8eaa3ad66f38c50d30b9b085072ae9fcd95 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:1beb32a6e93ec3b43d66cd054d38020386e05d80556277a01c6ec3e8835cb4db -->

## Current runtime decisions

Use one 300-second monotonic budget for provider polling, approval polling, managed processes and result acceptance. OS calls, storage locks and process cleanup may delay return. A timeout does not latch STOP or authorize a retry. An optional operator-specified final text check consumes one tool call and uses the current read permission. A successful check covers only that file condition.

Project installs check declared requirements offline. A failed check is recoverable by explicitly installing compatible local wheels and repeating verification; it never triggers command replay or a network resolver.

## Preserved V1 design decisions (original baseline: `280b990`)

<!-- /coderabbit-ai-generated:v1 -->

- Persist the complete ordered list of tool identities for each CLI round before executing it. Verify the reported outcomes against the database. Store no raw parameters or tool output in the execution journal. Do not replay side effects after a crash.
- Keep access profiles as permission ceilings. Scope optional Trusted mode to reading/listing in one existing workspace. Suggest suppresses tool execution and Ask requests approval. Bind the built-in handler to its existing schema; no executable plugin discovery.
- Recover from a failed local read only when the original objective names an alternative. Restrict the correction round to that read. Report verified contents rather than a model paraphrase. No automatic fallback account, hosted retry or command replay.
- Install operator-supplied, hash-checked offline wheels only in the project venv with approval, then repeat the package probe. Import GGUF copies explicitly after a hash, license reference and disk-space check; do not launch a server or fetch weights. A license reference is operator input, not license verification.
- Keep instruction-only skills backward-compatible. Offer an explicit full Git commit pin and compatibility metadata; unpinned installs remain possible. Disk-pressure cleanup only suggests old conversations; it never deletes them.

See the [operator commands](V1_LOCAL_OPERATIONS.md). The 300-second whole-objective deadline, explicit optional SHA-256 text condition, CLI tool-step journal and gateway objective lifecycle journal are implemented on the preserved PR #12 base. The integration branch adds a remaining-budget provider timeout cap and restore/workspace hardening; PR #15 workflow 47150375232 passed 9/9 on SHA `7d8579414a262b6dfd48aa46b82faffe81ba6399`. Check the latest workflow again after any new commit. General package repair beyond allowlisted host tools and hash-checked offline project wheels, FTS, universal model hardware assessment and Web/PWA are not V1 requirements.

<!-- /coderabbit-ai-generated:v1 -->


<!-- /coderabbit-ai-generated:v1 -->