# NotX Autonomy Foundation

This document distinguishes implemented foundations from planned autonomous features.

## SOUL.md

The repository ships a default `SOUL.md`. The operator may override it with `~/.notx/SOUL.md` (or `$NOTX_HOME/SOUL.md`). NotX reads it as identity and behavior context. It is not a permission file and cannot override tool authorization, emergency stop, or safety policy.

## Approval policy foundation

The configuration key `approval.mode` supports:

- `always_ask` (default): routine low/medium-risk actions require approval.
- `always_approval`: routine low/medium-risk actions may proceed without repeated prompts.

High- and critical-risk actions always require an explicit `Approve` response. The approval module retries unanswered terminal prompts after five minutes, with three reminders by default (four total attempts), then cancels. An explicit Cancel/No response cancels immediately. Missing input is never consent. This is synchronous terminal prompting, not a remote asynchronous notification service.

## Skills foundation

A skill is a directory containing a `SKILL.md` instruction document. The current manager can discover valid local skills, inspect a manifest, copy a local manifest into the NotX skills directory after explicit approval, and remove an installed skill after explicit approval. It does not execute skill code, download remote repositories, or automatically call tools described by a skill.

## Not yet implemented

- Autonomous model tool-call loop and complete built-in tool set.
- Remote GitHub skill discovery/installation with provenance and integrity verification.
- Environment-aware dependency installation and repair.
- Approval request queue with 5-minute reminders and automatic cancellation after configured retries.
- Browser automation, ADB phone control, Telegram, and general external integrations.
- Managed background service and cross-interface task orchestration.

Do not describe these roadmap items as working features until implementation and platform tests confirm them.


## Environment and dependency installer

`environment.py` detects the operating system, supported package manager, and common tools. The installer accepts only a fixed allowlist (`git`, `python`, `adb`, `curl`, `ffmpeg`), uses package-manager argument arrays, requires the configured approval policy, refuses automatic sudo/elevation, and verifies the tool is visible on PATH after installation. Unsupported OS/package mappings fail closed.
