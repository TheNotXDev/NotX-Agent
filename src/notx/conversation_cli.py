"""CLI for managing persistent NotX conversations."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import conversations as store


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="notx-conversations", description="Manage persistent local NotX conversations")
    sub = parser.add_subparsers(dest="action", required=True)
    new = sub.add_parser("new", help="Create a conversation")
    new.add_argument("--title", default="New conversation")
    new.add_argument("--project", default="")
    listing = sub.add_parser("list", help="List conversations")
    listing.add_argument("--project")
    show = sub.add_parser("show", help="Reopen and display a conversation")
    show.add_argument("id")
    add = sub.add_parser("add", help="Append a message")
    add.add_argument("id")
    add.add_argument("--role", choices=("user", "assistant", "system"), required=True)
    add.add_argument("content")
    search = sub.add_parser("search", help="Search message content")
    search.add_argument("query")
    search.add_argument("--project")
    delete = sub.add_parser("delete", help="Explicitly delete a conversation and its messages")
    delete.add_argument("id")
    sub.add_parser("status", help="Show storage size and database integrity")
    backup = sub.add_parser("backup", help="Back up the conversation database")
    backup.add_argument("destination", type=Path)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.action == "new":
            print(store.create_conversation(args.title, args.project))
        elif args.action == "list":
            print(json.dumps(store.list_conversations(args.project), indent=2, ensure_ascii=False))
        elif args.action == "show":
            print(json.dumps(store.get_conversation(args.id), indent=2, ensure_ascii=False))
        elif args.action == "add":
            store.append_message(args.id, args.role, args.content)
            print("Message saved.")
        elif args.action == "search":
            print(json.dumps(store.search_conversations(args.query, args.project), indent=2, ensure_ascii=False))
        elif args.action == "delete":
            if input("Permanently delete this conversation and its messages? [y/N] ").strip().lower() != "y":
                print("Cancelled.")
                return 1
            if not store.delete_conversation(args.id):
                print("Conversation not found.", file=sys.stderr)
                return 2
            print("Conversation deleted.")
        elif args.action == "status":
            print(json.dumps(store.storage_status(), indent=2))
        elif args.action == "backup":
            print(store.backup_conversations(args.destination))
        return 0
    except (RuntimeError, ValueError, OSError) as exc:
        print(f"Conversation error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
