<!-- coderabbit-ai-generated:v1 -->

# Hermes source analysis for NotX V1

## Corpus and licence

The supplied workspace has an empty inputs directory. Neither 50__Hermes_agent.zip (described as the large tree), hermes-agent-main.zip (also called hermes-agent-main(1).zip in the directive), nor the research PDF is present. Archive size, complementarity, CRCs and earlier line numbers could not be independently verified. The recovered developer package was not supplied. This requirement is **BLOCKED** until the Owner provides the exact files.

Separately, the public [NousResearch/hermes-agent reference](https://github.com/NousResearch/hermes-agent/tree/5c3aaed6830356add792602acafc90d20b40c65e) was inspected at `5c3aaed6830356add792602acafc90d20b40c65e`. Its root LICENSE is MIT, copyright 2025 Nous Research. The tree has additional licences in optional skills and plugins, so root terms are not applied blindly to nested code. NotX adopted general patterns using its own code and data model. No Hermes source, bundled skills or assets were copied or run. No third-party code notice is added for this research-only use.

| Topic | Source implementation directly inspected in the public reference | NotX mapping and reuse decision |
|---|---|---|
| Entry points and terminal | `pyproject.toml:607`, `hermes_cli/main.py:3205–3250`. The script delegates to a command entry point; the entry normalizes stdio and starts platform bootstrap checks before dispatch. | Keep `notx.cli` and its two scripts. No bootstrap/updater or code reuse. |
| Setup and validation | `hermes_cli/setup.py:79–122,203–245,262–280`. Separate TTY checks, masked entry, navigation control flow and replay within sections. | `cli._setup` validates before one atomic config update. Selection and masked input remain distinct. No replay machinery copied. |
| Keyboard selection | `hermes_cli/curses_ui.py:681–738,848–869`. Selection has a cursor; numbered fallback converts indices to choices and preserves explicit cancellation. | `setup_menu.py` uses standard library key readers with a numbered fallback and no curses dependency. |
| Objective loop | `agent/conversation_loop.py:1756–1788` assembles and gates each iteration against an iteration budget. | Keep NotX's own round and call caps. A durable plan and wall-clock budget remain open. |
| Registry and dispatch | `tools/registry.py:954–975,1014–1060` associates definitions with readiness checks and dispatches known handlers after argument validation. | A single handler registry is the target. Keep the current NotX gate during migration; no dynamic plugin handling added. |
| Terminal process execution | `tools/terminal_tool.py:1570–1640` opts into foreground or supervised background operation and distinguishes approval paths from runtime parameters. | Retain NotX argv execution and STOP supervisor. Do not adopt shell execution or background jobs. |
| Approvals | `tools/approval.py:1–27` delegates to `approval/gate.py`; <!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:9d82366fafeb5d02b400e8f00e1b90f552cb6bae77159a24433a390b479a4087 -->

`approval/gate.py:1320–1356,1393–1418` separates fixed command rules from the explicit human decision path.

<!-- /coderabbit-ai-generated:v1 --> | Keep NotX's literal high-risk confirmation. Do not copy heuristic rules or bypass modes. |
| Python environments | `hermes_cli/venv_sync.py:348–384` checks ownership before mutating selected project environments. | Preserve explicit host installs and design future Python installs to require an active, user-selected venv. No environment replacement logic copied. |
| Skills | `tools/skills_tool.py:264–318` scans instruction manifests, derives metadata and filters by environment. `tools/skills_hub.py:387–424` records trust and content hashes when installing. | Keep instruction-only `skills.py` and existing containment. Metadata and pinning remain open; no downloaded script execution. |
| Provider and local endpoint selection | `hermes_cli/main_provider_setup.py:320–395` distinguishes catalog selection and custom OpenAI-compatible endpoint, collects optional masked credentials and persists after validation. `hermes_cli/models_detect.py:74–109` distinguishes configured credentials from selection. | `providers.py` and `provider_profiles.py` retain operator-selected local/hosted profiles. No automatic fallback or downloaded model lifecycle adopted. |
| Sessions | `hermes_state.py:312–338` delegates create/reopen/end to persistent storage. `agent/turn_tool_round.py:134–164` aborts dispatch when pre-dispatch persistence fails. | `conversations.py` remains SQLite authority. CLI journals a minimal pending record before dispatch and never auto-replays it. Pattern only. |
| Error recovery and verification | `agent/conversation_loop.py:1588–1625` routes failures to classified turn phases. `agent/turn_tool_round.py:134–164` short-circuits failed persistence. | NotX classifies command exit and STOP as outcomes. Recoverable errors return feedback to the model but there is no silent provider retry or switch. |
| Platform and installer | `scripts/install.sh:444–480` checks a staged executable runs and detects Termux independently of Linux uname; the reference uses a separate Android package. | NotX has its own detection and package mapping; public upstream Android behaviour does not verify NotX on Termux. |
