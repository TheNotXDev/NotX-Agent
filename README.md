# NOTX

<p align="center">
  <strong>I don't just process commands.</strong><br>
  <strong>I understand objectives.</strong><br>
  <strong>I plan. I adapt. I execute.</strong>
</p>

<p align="center">
  <em>A general-purpose autonomous AI agent designed to run in your own environment.</em>
</p>

---

## About

**NotX Agent** is a general-purpose AI agent project focused on objective-driven assistance, configurable AI providers, tools, integrations, terminal workflows, persistent memory, and a dedicated API.

NotX is being built to run in environments controlled by its operator, including Linux systems, PCs, laptops, VPS instances, and supported mobile/container environments. Its capabilities depend on the host platform, configured provider, installed tools, and permissions explicitly granted by the operator.

## Project status

NotX is currently in early development. The repository is being prepared before implementation begins.

- [x] Project identity and initial scope
- [x] Initial README and repository setup
- [x] Python package and initial CLI
- [x] Local configuration and access-profile selection
- [x] Local notes-based memory
- [x] Provider configuration storage
- [x] Initial automated test suite
- [ ] Live AI inference and provider adapters
- [ ] Permission-enforced tool and integration framework
- [ ] Local API gateway
- [ ] Termux/Linux validation

Features marked implemented are present in the repository. Items described as planned or not implemented are not yet available.

## Planned V1 features

- **Setup wizard** — guided first-time configuration.
- **Access manager** — configure Standard, Custom, or Full System access.
- **AI provider configuration** — connect supported hosted providers, custom API-compatible endpoints, or local models.
- **Model selection** — choose and configure the model used by the agent.
- **Terminal agent** — perform operator-authorized terminal workflows.
- **Tools and integrations** — add explicitly authorized capabilities.
- **Persistent memory** — retain useful context between sessions.
- **API gateway** — expose a dedicated API for approved clients and workflows.

## Access modes

NotX is designed around operator-configured permissions:

| Mode | Planned behavior |
|---|---|
| **Standard** | Basic capabilities and explicitly enabled tools; no automatic access to private files or accounts. |
| **Custom** | Discover supported integrations and let the operator select and authorize each one with scoped permissions. |
| **Full System** | Broader operating-system and filesystem capabilities, subject to clear warnings, explicit authorization, and available OS controls. |

Installing an application does not automatically authorize NotX to access its account or private data. Integrations must use an appropriate authorization method, such as OAuth, API credentials, or explicit local permissions.

## AI providers

The planned provider architecture will support official provider adapters, local inference, and custom endpoints.

- Official provider integrations will be documented as they are implemented.
- Custom provider configuration will allow an operator to supply a compatible API base URL, model name, and API key.
- Local model support is planned for compatible runtimes such as llama.cpp.
- Provider API keys and billing accounts are managed by the operator. NotX does not include or purchase provider credits.

**Note:** A ChatGPT subscription does not automatically include API usage. Hosted providers may require a separate API key and billing setup.

## Planned CLI

The following commands are design targets and are not available yet:

| Command | Purpose |
|---|---|
| `notx setup` | Initial setup wizard |
| `notx acc` | Access and permission configuration |
| `notx model` | Provider and model configuration |
| `notx tools` | Manage tools and integrations |
| `notx terminal` | Start terminal-based agent interaction |
| `notx memory` | Inspect and manage persistent memory |
| `notx gateway` | Run the API gateway |
| `notx update` | Update NotX |

## Security and operator control

NotX is intended to be capable without taking control away from its operator.

The implementation will prioritize:

- Explicit authorization and least-privilege access.
- Clear confirmation for high-impact or destructive operations.
- Protected configuration and credentials.
- Auditable tool activity.
- A reliable operator-controlled stop mechanism.
- No automatic access to private accounts, files, or devices merely because an app is installed.

Never commit API keys, access tokens, passwords, or private configuration files to this repository.

## Installation

**Not available yet.** Installation instructions will be published after the first working release. Development and testing instructions will be added alongside the initial code.

## Development and testing

The project is preparing its initial codebase. Once the first implementation is committed, this section will include:

- Supported Python and platform versions.
- Termux/Linux setup commands.
- Dependency installation.
- Configuration instructions.
- Unit and integration test commands.
- Known platform limitations.

## Roadmap

1. Repository and project scaffolding.
2. Core configuration, CLI, and setup wizard.
3. Provider adapters and model routing.
4. Access manager and permission checks.
5. Tool framework and terminal workflows.
6. Memory and API gateway.
7. Automated tests, documentation, and first release.

## Contributing

Contributions, bug reports, and thoughtful feature proposals will be welcome once the contribution guidelines and development workflow are published. Please open an issue before starting a large change.

## License

The project license has not been added yet. A license will be selected and committed before public distribution. Until then, do not assume that the repository is open for reuse or redistribution.

---

<p align="center">
  <sub>NOTX — Objective-driven AI, under operator control.</sub>
</p>
