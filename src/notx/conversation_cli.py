"""CLI for managing persistent NotX conversations."""
from __future__ import annotations

import argparse
import json
import sys
import os
import sqlite3
import stat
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
    steps = sub.add_parser("steps", help="Show the latest recorded tool steps for a conversation")
    steps.add_argument("id")
    add = sub.add_parser("add", help="Append a message")
    add.add_argument("id")
    add.add_argument("--role", choices=("user", "assistant", "system"), required=True)
    add.add_argument("content")
    search = sub.add_parser("search", help="Search message content")
    search.add_argument("query")
    search.add_argument("--project")
    delete = sub.add_parser("delete", help="Explicitly delete a conversation and its messages")
    delete.add_argument("id")
    attach = sub.add_parser("attach", help="Store a regular file locally with a conversation")
    attach.add_argument("id")
    attach.add_argument("file", type=Path)
    files = sub.add_parser("attachments", help="List attachment metadata")
    files.add_argument("id")
    export = sub.add_parser("export-attachment", help="Copy an attachment to a new file")
    export.add_argument("id")
    export.add_argument("attachment_id", type=int)
    export.add_argument("destination", type=Path)
    sub.add_parser("cleanup-candidates", help="Suggest inactive conversations when disk space is low; never deletes")
    sub.add_parser("status", help="Show storage size and database integrity")
    backup = sub.add_parser("backup", help="Back up the conversation database")
    backup.add_argument("destination", type=Path)
    restore = sub.add_parser("restore", help="Verify and restore a backup into an empty NotX state directory")
    restore.add_argument("source", type=Path)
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
        elif args.action == "steps":
            print(json.dumps(store.list_tool_steps(args.id), indent=2))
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
        elif args.action == "attach":
            if not args.file.is_file():
                raise ValueError("Choose a regular file.")
            with args.file.open("rb") as source:
                if not stat.S_ISREG(os.fstat(source.fileno()).st_mode):
                    raise ValueError("Choose a regular file.")
                data = source.read(store.MAX_ATTACHMENT_BYTES + 1)
            print(store.add_attachment(args.id, args.file.name, data))
        elif args.action == "attachments":
            print(json.dumps(store.list_attachments(args.id), indent=2))
        elif args.action == "export-attachment":
            data = store.read_attachment(args.id, args.attachment_id)
            with open(args.destination, "xb", opener=lambda name, flags: os.open(name, flags, 0o600)) as dest:
                dest.write(data)
        elif args.action == "cleanup-candidates":
            print(json.dumps(store.cleanup_candidates(), indent=2))
        elif args.action == "status":
            print(json.dumps(store.storage_status(), indent=2))
        elif args.action == "backup":
            print(store.backup_conversations(args.destination))
        elif args.action == "restore":
            print(store.restore_conversations(args.source))
        return 0
    except sqlite3.Error:
        print("Conversation database unavailable. Check storage and backup integrity.", file=sys.stderr)
        return 2
    except (RuntimeError, ValueError, OSError, EOFError) as exc:
        print(f"Conversation error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
