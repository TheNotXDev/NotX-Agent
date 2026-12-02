<!-- coderabbit-ai-generated:v1 -->
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:21a00a08021c19506c736a3e8021540a8844c2297ac8cc30c0c6dc81d72f142b -->


# NotX V1 implementation decisions

Baseline: audit branch at 532025c2d5783e6172e54cfa5c9a9225cb940f68. The branch contains PR #11 and its #10 base, plus integrated fixes from #6. PR #10's branch remains separate and has a base conflict with #6. Reuse the audit branch and preserve the original PRs.

| Area | Decision and rejected alternative | Evidence target |
|---|---|---|
| Core and permissions (V1-04–06, 10–11) | Preserve the bounded loop and existing access checks. Add a CLI execution journal in SQLite using only tool identity and outcome; never write arguments or raw tool output. Commit a pending step before dispatch and do not auto-replay work after a crash. Treat a nonzero command exit as failure, preserving recovery through ordinary tool errors. A model answer is distinct from the journal, which can verify process results but cannot prove arbitrary semantic outcomes. Do not expand automatic execution permissions. | Test durable ordering, persistence failure, interrupted steps, recovery, and deletion. |
| Setup (V1-01–03, 07–08) | Add a standard library selection layer: POSIX cbreak and Windows console keys, with numbered/text fallback. A selector restores the terminal before masked entry. Cancel before writing, restart after validation failure, and preserve standalone installation and model verification so setup does not make paid calls or download models. Avoid a mandatory terminal library and platform-specific wheels. | Exercise fallback, PTY arrows, Escape, saved config and live local verification. |
| Scope (V1-14) | Withdraw Discord and Telegram from the active V1 CLI and optional dependencies while preserving legacy source and config. Leave the existing permission-gated ADB support unchanged; broader app control remains deferred. Existing bot modules can be restored by a future feature change; do not add a hidden runtime switch. No voice implementation or speech dependencies were present. | CLI help and fresh wheel without optional integration packages. |
| Hermes (P0 research) | The supplied large source-tree ZIP and small root-file ZIP are complementary (28,214 + 79 files after stripping roots; zero path overlap; both CRC-valid). Root MIT licence is confirmed in the small archive; nested skills/plugins have separate licences. First-pass source modules and line ranges are recorded in `HERMES_SOURCE_ANALYSIS.md`. No code copied in this research commit; pattern adoption is preferred. Any future copied code requires per-file licence review and attribution. ZIPs have no `.git`, so exact source revision remains unverified. | `HERMES_SOURCE_ANALYSIS.md`; source files and line ranges directly inspected. |
| Platform and branding (V1-12–13, 16) | Operator acceptance requires real target systems. Defer the gradient dashboard until the core acceptance gate is met. Keep existing plain output and no new runtime dependencies. | CI and physical-device evidence tracked separately. |

For system installs and remote skill downloads, this deliberately tightens the old routine approval contract: Always Approval may no longer preauthorize those actions. Local skill installation and the established workspace write policy are unchanged. A verified backup can only be restored into an empty state, via a staged SQLite copy and no-replace publish.

Still open: handler-driven registry migration, scoped Suggest/Ask/Trusted policies over access profiles, complete plan state and wall-clock budget, skill compatibility and pinning, venv/project package workflow, FTS fallback, and local model lifecycle. No Web/PWA implementation without approved requirements.


<!-- /coderabbit-ai-generated:v1 -->