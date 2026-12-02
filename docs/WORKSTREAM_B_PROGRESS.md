# NotX Agent — Workstream B Implementation Tracker

**Repository:** TheNotXDev/NotX-Agent  
**Current implementation branch:** `feature/conversation-persistence-pr6-integration`  
**Current PR:** #10 (draft, unmerged)  
**Baseline:** PR #6 head `e35c5d2e4e8e731adcc4dd11a20894b8847732f3`

Statuses: NOT STARTED · IN PROGRESS · IMPLEMENTED · FEATURE-TESTED · BLOCKED

A requirement is not FEATURE-TESTED until its relevant feature tests have actually passed. A queued workflow is not a pass. This tracker records implementation evidence, not overall project acceptance.

| ID | Workstream B requirement | Status | Evidence / remaining work |
|---|---|---|---|
| B-01 | Objective runtime, bounded multi-step tool execution and result reporting | FEATURE-TESTED | PR #6 head CI run 46738701597: 9/9 jobs passed. |
| B-02 | Structured tool registry and Standard/Custom/Full permission profiles | FEATURE-TESTED | PR #6 head CI run 46738701597 passed; retain explicit dispatcher and approval gates. |
| B-03 | Explicit grants/revocation and approval enforcement | FEATURE-TESTED | PR #6 head CI run 46738701597 passed. |
| B-04 | Emergency STOP and managed subprocess termination | FEATURE-TESTED | PR #6 head CI run 46738701597 passed on Linux, Windows and macOS CI. Physical Android/Termux remains separate. |
| B-05 | Persistent conversation database, timestamped messages, schema versioning and project separation | IN PROGRESS | Implemented in PR #10; conversation-focused and full CI jobs are queued. |
| B-06 | Conversation reopen, search, explicit deletion and cascade cleanup | IN PROGRESS | Storage APIs and management CLI added in PR #10; feature tests await CI. |
| B-07 | Interactive `notx run` persistence and conversation continuation | IN PROGRESS | CLI integration and tests added in PR #10; CI pending. |
| B-08 | Separate user preferences and per-project context storage | IN PROGRESS | SQLite tables/APIs and tests added in PR #10; CI pending. |
| B-09 | Conversation backup, integrity status and storage monitoring | IN PROGRESS | Backup/status APIs and tests added in PR #10; CI pending. |
| B-10 | Attachment storage and attachment/index cleanup | NOT STARTED | No existing attachment persistence/index implementation was confirmed. |
| B-11 | Provider configuration and model verification | IMPLEMENTED | Existing single-provider configuration and verification code exist; live provider verification requires operator-controlled credentials. |
| B-12 | Multiple independently stored provider configurations and user-controlled switching | NOT STARTED | Current inspected configuration is a single active provider object. |
| B-13 | Local model configuration and hardware/compatibility detection | IN PROGRESS | Local provider and environment diagnostics exist; model installation/compatibility acceptance tests remain. |
| B-14 | No silent provider fallback or unexpected credit consumption | IN PROGRESS | Must be verified against the consolidated provider requirements with focused tests. |
| B-15 | Hosted/local speech-to-text and text-to-speech, voice IDs and quota/failure handling | NOT STARTED | No voice implementation verified in the inspected repository. |
| B-16 | Voice workflows for applicable Discord/Telegram interfaces | NOT STARTED | Depends on B-15 and approved interface contracts. |
| B-17 | Instruction-skill discovery, inspection, controlled installation and removal | FEATURE-TESTED | Existing instruction-only skill implementation and PR #6 CI coverage. No downloaded skill code is executed. |
| B-18 | Tool/plugin integration and executable plugin lifecycle | NOT STARTED | Existing instruction-skill support is not a general plugin integration system. |
| B-19 | Scheduled/recurring tasks, execution history, cancellation and STOP-aware scheduling | NOT STARTED | No scheduler implementation verified. |
| B-20 | Windows, Linux and macOS setup/onboarding and dependency diagnostics | IN PROGRESS | Existing setup/diagnostics and CI coverage exist; full platform installation workflows need feature verification. |
| B-21 | Android/Termux installation and real-device compatibility | BLOCKED | Requires physical Android/Termux operator verification; no device test session available in this environment. |
| B-22 | Shared core and CLI integration | FEATURE-TESTED | Existing CLI and PR #6 CI; new persistent-chat integration is tracked separately in B-07. |
| B-23 | Discord/Telegram adapter integration | IMPLEMENTED | Chat-only adapters exist. Live service authentication and end-to-end checks remain operator-dependent. |
| B-24 | Owner-approved Web/PWA requirements | BLOCKED | Awaiting Workstream A's exact approved requirement specifications; no speculative scope will be added. |
| B-25 | Local data organization, configuration/credential separation and migration/recovery | IN PROGRESS | Existing config separation plus conversation DB/backup implementation in PR #10; migrations and recovery need feature tests. |
| B-26 | README, architecture, provider and installation documentation/licence notices | IN PROGRESS | Existing documentation exists; reconciliation against final implemented behavior remains. |

## Active implementation evidence

- PR #6: https://github.com/TheNotXDev/NotX-Agent/pull/6
- PR #10: https://github.com/TheNotXDev/NotX-Agent/pull/10
- PR #10 head: `9ea5231e0b459986e84b5f22328c87d6cac7a985`
- PR #10 workflow run: https://github.com/TheNotXDev/NotX-Agent/actions/runs/46835003124 (queued when this tracker was written)

## Important integration note

PR #8 was based on the older foundation branch and its Ubuntu test jobs exposed four pre-existing baseline failures. PR #9 was an initial stacked chat-integration attempt on that same older base. PR #10 re-applies the conversation storage and chat integration work directly on PR #6's tested head to avoid inheriting those baseline failures. PR #8 and PR #9 remain unmerged; do not merge either stack without reconciling the implementation and the Project Owner's approval.

## Verification limits

- PR #6 CI evidence does not prove live provider connectivity or physical Android/Termux compatibility.
- PR #10 is not FEATURE-TESTED until all required CI jobs complete successfully.
- No voice, scheduler, multi-provider profile, attachment/index cleanup or Web/PWA implementation is claimed complete.
- No PR has been merged and no release has been made.
