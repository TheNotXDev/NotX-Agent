# Hermes source analysis for NotX V1

## Corpus actually inspected

The two Owner-supplied archives are present in the execution workspace:

- `50% Hermes agent(1).zip`: 112,228,081 bytes; 29,514 ZIP entries, of which 28,214 are files after stripping the archive root. It contains the large implementation tree: `agent/`, `hermes_cli/`, `tools/`, `approval/`, `providers/`, `skills/`, `terminal_backends/`, `persistence/`, `tests/`, and related packages.
- `hermes-agent-main(1).zip`: 1,013,033 bytes; 80 ZIP entries, of which 79 are files. It contains root-level project metadata and entry files such as `cli.py`, `run_agent.py`, `pyproject.toml`, `setup.py`, `README.md`, `SECURITY.md`, and `LICENSE`.

Both archives passed ZIP CRC validation. After removing their different top-level directory names, they have **zero path overlap**. Neither archive contains a `.git` directory, so the precise upstream commit represented by these snapshots cannot be established from Git metadata. The large archive is the more complete implementation corpus; the small archive complements it with root-level packaging, entry-point, policy and license files. They are not competing copies.

The additional recovered developer-package ZIP in the workspace was not used as a substitute for either requested archive.

## Licence and reuse decision

The small archive's root `LICENSE` is MIT, copyright 2025 Nous Research. The large source tree contains nested licences/notices for separately bundled skills and plugins (including Apache-2.0 and third-party MIT notices). Therefore, the root MIT licence must not be assumed to override a nested component's own terms.

For this first pass, **no Hermes code has been copied into NotX**. The inspected material is used as an architectural reference. This avoids accidental mixing of nested third-party code and avoids importing Hermes-specific dependencies or complexity. If a later change copies/adapts any small self-contained Hermes implementation, first check that exact source file's applicable licence/header, retain the required copyright and licence text, add an entry to a NotX third-party notice file, and document the copied lines and reason. The ZIPs lack Git history, so source revision provenance remains unverified.

## Source-to-NotX mapping

The paths and line numbers below refer to the large archive root `50% Hermes agent/`, unless otherwise stated. These are direct source inspections, not claims inferred only from a README or research PDF.

| Area | Hermes source inspected and behaviour | NotX mapping / decision |
|---|---|---|
| CLI and entry points | Small archive: `cli.py`, `run_agent.py`, `hermes`, `setup.py`, `pyproject.toml`. Root files establish the command/packaging boundary; the small archive is metadata/entry-point coverage, not the core implementation tree. | Keep NotX's `src/notx/cli.py` and its own console scripts. No Hermes launcher or bootstrap copied. |
| Guided setup and navigation | `hermes_cli/setup.py:79-125` checks interactive stdin and gives a separate non-interactive path; `:127-203` defines cancel/go-back control flow and navigation state; `:203-280` runs setup steps and supports menu choice; `:333-358` handles secret prompts; `:379-414` configures a provider. | NotX: `src/notx/cli.py` and `src/notx/setup_menu.py`. Reuse the separation of TTY detection, cancellation/back-navigation and secret input as design guidance. Keep NotX's standard-library implementation and numbered fallback; do not import Hermes curses/menu dependencies. |
| Provider selection | `hermes_cli/main_provider_setup.py:396-476` handles indexed choices, provider picker and custom endpoint mode; `:721-782` handles API-key configuration; `:504-568` persists custom-provider configuration. | NotX: `providers.py`, `provider_profiles.py`, and CLI model/setup commands. Preserve explicit profile selection, masked secrets and validation before saving. No automatic fallback or credentials copied. |
| Objective/conversation loop | `agent/conversation_loop.py:1472-1566` defines loop state; `:1588-1620` runs API retry logic; `:1657-1819` executes a conversation turn; `:1820-1888` is the outer conversation loop. | NotX: `src/notx/agent.py`. Keep NotX's smaller bounded loop. Add typed budgets and durable plan/step state natively; do not port Hermes' large provider/context-engine machinery. |
| Tool-call validation and persist-before-side-effect | `agent/turn_tool_round.py:50-90` validates a tool round; `:91-132` normalizes/deduplicates and stages calls; `:133-156` persists the assistant tool-call turn before dispatch and stops if canonical persistence fails. | NotX: `agent.py`, `execution_journal.py`, `conversations.py`. This confirms the value of durable pre-execution records. NotX already journals a pending step before tool dispatch; retain and strengthen failure-path tests. No source copied. |
| Tool registry and dispatch | `tools/registry.py:130-185` discovers tools and defines `ToolEntry`; `:532` begins `ToolRegistry`; the registry implementation extends through line 1145. | NotX: `tools.py` and `tool_runtime.py`. The current NotX implementation now uses a schema/handler registry for built-in tools and dispatches registered handlers behind its access, approval and STOP checks. Keep the compact built-in registry; executable third-party plugin discovery remains deferred. |
| Approval and authorization | `tools/terminal_tool.py:1168-1255` defines rejection/approval verdict and execution planning; `:1513-1548` applies pre-execution guards; `:1570-1707` is the terminal tool entry path. `agent/tool_executor.py:689-772` applies scope checks, hooks and guardrails before the single dispatch. | NotX: `approvals.py`, `access.py`, `tool_runtime.py`, `safety.py`. Preserve NotX's fixed high-risk confirmation and enforce policy at a shared dispatch boundary. Do not copy shell heuristics or treat prompts as a security sandbox. |
| Terminal process lifecycle | `terminal_backends/process_registry.py:131-265` defines process session state; `:266` begins the registry; `tools/terminal_tool.py:1419-1496` runs foreground commands and `:1570-1707` coordinates terminal execution. | NotX: `safety.py` and `environment.py`. Keep argv-only execution, deadlines, STOP propagation and process-tree supervision. Do not adopt Hermes' Docker/background backend matrix for V1. |
| Python/environment verification | `agent/verify/environment.py:20-48` loads/saves/detects a project verification manifest. | NotX: `environment.py` and `project_packages.py`. NotX now has allowlisted host dependency inspection/installation and operator-supplied offline wheel installation into a workspace `.venv`, followed by a distribution probe. The Hermes module is a project verification recipe, not a complete general package installer; general dependency resolution and automatic repair remain unfinished. |
| Skills discovery and trust | `tools/skills_tool.py:172-285` categorizes, filters and catalogs skill manifests; `:485-546` parses readiness/metadata; `:554-633` resolves and logs security warnings; `:634-778` serves skill views. `tools/skills_hub_install.py:34-62` validates install paths and `:181-291` installs from quarantine and hashes bundle content. | NotX: `skills.py` and future registry handlers. Keep instruction-only skills and never execute downloaded scripts automatically. Add metadata/compatibility, hash pinning and source provenance. Reuse patterns only; no Hermes skill or plugin bundle copied. |
| Session persistence | `agent/turn_tool_round.py:133-156` demonstrates durable tool-call persistence before effects; `agent/tool_executor.py:1095-1175` records tool outcomes and persists results. | NotX: `conversations.py`, `execution_journal.py`, and the foreground chat path. NotX has local SQLite conversation, attachment and tool-step persistence with tested backup/restore and lifecycle behavior. Durable gateway-to-conversation association remains unfinished. |
| Recovery and outcome reporting | `agent/turn_tool_round.py:148-156` aborts on failed persistence; `agent/tool_executor.py:1095-1175` distinguishes blocked/error/observed outcomes and persists tool results. | NotX: `agent.py`, `execution_journal.py`, acceptance tests. Build final reports from recorded outcomes, not model prose; recovery must be explicitly tested with real subprocess failures and live model trials. |

## Important limits of this inspection

- The large archive is a very broad, modular Hermes snapshot (28,214 files); this report records the directly inspected modules and exact line ranges above, not a claim that all 28,214 files were read line-by-line.
- No source revision SHA can be verified because the archives contain no `.git` directory.
- The root MIT licence is confirmed from the small archive. Nested skills/plugins carry their own licence files; do not copy them under the root licence without separate review.
- No Hermes implementation code was copied in this change.
- This report is a source-based first-pass architecture map. It does not establish that NotX has implemented all mapped capabilities.

## Next implementation targets

1. Continue adversarial testing of the handler-backed built-in registry and confirm every handler remains behind one authorization/approval/STOP path.
2. Add persisted plan objects, typed round/tool-call/wall-clock budgets and final reports generated from observed step outcomes.
3. Extend the offline project-wheel workflow only where acceptance requires it; general dependency resolution and automatic repair are not implemented.
4. Add skill metadata, compatibility and pinned integrity checks without automatic script execution.
5. Add scoped Suggest/Ask/Trusted modes while keeping high/critical actions approval-protected.
6. Complete end-to-end recovery trials and native Android ARM64 Termux testing when a physical device is available.
