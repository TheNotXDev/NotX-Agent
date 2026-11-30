"""NotX command line interface."""
from __future__ import annotations

import argparse
import getpass
import json
import shlex
import subprocess
import sys

from . import __description__
from .access import MODES, current_access_mode, set_access_mode
from .config import CONFIG_FILE, load_config, save_config
from .memory import add_note, list_notes
from .providers import BUILTIN_PROVIDERS, validate_provider


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="notx", description=__description__)
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("status", help="Show local NotX configuration status")
    sub.add_parser("setup", help="Run the first-time setup wizard")
    acc = sub.add_parser("acc", help="View or change access profile")
    acc.add_argument("mode", nargs="?", choices=tuple(MODES))
    model = sub.add_parser("model", help="View or configure an AI provider")
    model.add_argument("--provider", choices=BUILTIN_PROVIDERS)
    model.add_argument("--name", help="Model identifier")
    model.add_argument("--base-url", default="")
    model.add_argument("--api-key", help="API key (if omitted, prompt securely)")
    mem = sub.add_parser("memory", help="Manage local notes")
    mem.add_argument("action", choices=("list", "add"), nargs="?", default="list")
    mem.add_argument("text", nargs="*")
    tools = sub.add_parser("tools", help="Show available tool status")
    tools.add_parser("list", help="List registered tools")
    terminal = sub.add_parser("terminal", help="Run one explicitly supplied local command")
    terminal.add_argument("shell_command", nargs=argparse.REMAINDER)
    sub.add_parser("gateway", help="Show API gateway implementation status")
    sub.add_parser("update", help="Show update instructions")
    return parser


def _setup() -> int:
    print("NOTX — I don't just process commands. I understand objectives.")
    print("First-time local setup")
    mode = input("Access profile [standard/custom/full] (standard): ").strip().lower() or "standard"
    if mode not in MODES:
        print("Invalid access profile.", file=sys.stderr)
        return 2
    config = load_config()
    config["access"]["mode"] = mode
    save_config(config)
    print(f"Configuration saved: {CONFIG_FILE}")
    print("No AI provider was connected. Configure one later with: notx model")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.command in (None,):
        _parser().print_help()
        return 0
    if args.command == "setup":
        return _setup()
    if args.command == "status":
        config = load_config()
        safe = {
            "config_file": str(CONFIG_FILE),
            "access_mode": config["access"].get("mode", "standard"),
            "provider": config["provider"].get("name", "none"),
            "model": config["provider"].get("model", ""),
            "memory_enabled": config["memory"].get("enabled", True),
        }
        print(json.dumps(safe, indent=2))
        return 0
    if args.command == "acc":
        if args.mode:
            set_access_mode(args.mode)
        mode = current_access_mode()
        print(f"Access profile: {mode}\n{MODES[mode]}")
        return 0
    if args.command == "model":
        if not args.provider:
            cfg = load_config()["provider"]
            print(f"Provider: {cfg.get('name') or 'none'}")
            print(f"Model: {cfg.get('model') or 'not configured'}")
            print(f"Base URL: {cfg.get('base_url') or 'default'}")
            return 0
        if not args.name:
            print("--name is required when configuring a provider.", file=sys.stderr)
            return 2
        try:
            settings = validate_provider(args.provider, args.name, args.base_url)
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 2
        api_key = args.api_key
        if settings.name not in ("local",) and not api_key:
            api_key = getpass.getpass("API key (input hidden; leave blank to skip): ")
        config = load_config()
        config["provider"] = {
            "name": settings.name,
            "model": settings.model,
            "base_url": settings.base_url,
            "api_key": api_key or "",
        }
        save_config(config)
        print(f"Saved provider configuration for {settings.name} / {settings.model}.")
        print("This stores settings only; live inference adapters are not implemented yet.")
        return 0
    if args.command == "memory":
        if args.action == "add":
            note_text = " ".join(args.text).strip()
            if not note_text:
                print("Provide note text: notx memory add <text>", file=sys.stderr)
                return 2
            add_note(note_text)
            print("Note saved locally.")
        else:
            notes = list_notes()
            if not notes:
                print("No saved notes.")
            for index, note in enumerate(notes, start=1):
                print(f"{index}. {note['text']} ({note['created_at']})")
        return 0
    if args.command == "tools":
        print("No external tools are registered yet.")
        print("Tool execution will require explicit operator authorization.")
        return 0
    if args.command == "terminal":
        command = args.shell_command
        if command and command[0] == "--":
            command = command[1:]
        if not command:
            print("Usage: notx terminal -- <command>", file=sys.stderr)
            return 2
        print("Command to execute:", shlex.join(command))
        confirm = input("Run this command on this machine? [y/N] ").strip().lower()
        if confirm != "y":
            print("Cancelled.")
            return 1
        completed = subprocess.run(command, check=False)
        return completed.returncode
    if args.command == "gateway":
        print("API gateway is not implemented yet.")
        return 0
    if args.command == "update":
        print("Update workflow is not implemented yet.")
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
