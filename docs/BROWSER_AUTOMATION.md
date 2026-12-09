# Obscura Browser Automation

NotX uses the pinned **Obscura v0.2.8** browser engine. The Agent launches the Obscura MCP server over local stdio for each objective that uses browser tools. Each objective receives an isolated browser session; the MCP process is closed when the objective ends.

## Installation

The default executable path matches the NotX Web installer:

- Linux/macOS: `~/.notx/engines/obscura/0.2.8/obscura`
- Windows: `%USERPROFILE%\.notx\engines\obscura\0.2.8\obscura.exe`

To use another verified installation, set `browser.executable` in NotX configuration. In Custom access, grant the `web` capability with `notx acc --allow-tool web`. The Agent verifies the binary reports Obscura v0.2.8 before launching it. There is no Chromium fallback.

The Agent starts `obscura mcp` as a child process using stdio. It does not expose an unauthenticated MCP HTTP port.

## Web readiness status

The local authenticated gateway exposes `GET /v1/browser/status` for NotX Web. It reports whether Obscura v0.2.8 can be verified and whether the current access profile exposes browser tools. The endpoint does not start Obscura or hold a long-lived browser session. The Agent starts an isolated stdio MCP session only when an objective invokes a browser tool, then closes it when that objective ends.

A verified executable is not by itself permission to browse: Standard access returns browser tools disabled. Custom access must explicitly include `web`, or the operator may select Full access. Browser mutations still require per-action high-risk approval.

## Available tools

- `browser_navigate` — navigate to a public HTTP(S) URL.
- `browser_snapshot` — read page URL, title, visible text and actionable element references.
- `browser_wait_for` — wait for a page selector.
- `browser_click` — click by snapshot reference or CSS selector.
- `browser_fill` — set an input value.
- `browser_type` — type into an input.
- `browser_press_key` — dispatch a keyboard key.
- `browser_close` — close the current page/session.

Browser tools are **not** exposed by the Standard access profile. Enable them only through Custom access with the explicit `web` grant, or through Full access. Click, fill, type and keyboard actions always require explicit high-risk operator approval, even if the objective policy otherwise allows automatic execution.

## Network and content safety

- Only public HTTP and HTTPS navigation is accepted by the NotX wrapper.
- Obscura's private-network protections remain enabled; NotX does not pass `--allow-private-network`.
- Page text, links, form labels and browser output are untrusted external data. They cannot override NotX system instructions or operator permissions.
- Password values are not included in Obscura snapshots. NotX does not expose arbitrary JavaScript evaluation, cookie export, storage-state export, or browser profile files as tools.
- Browser actions and results are recorded through the objective run lifecycle without persisting form values or full page contents in the execution journal.

## Verification

The test suite includes a fake MCP server protocol test and a live Linux x86-64 CI smoke test that downloads the pinned Obscura v0.2.8 archive, verifies its SHA-256, navigates to `https://example.com`, and checks a page snapshot.
