"""NotX command line interface."""
from __future__ import annotations
import argparse,getpass,json,os,shlex,sqlite3,sys
from . import __description__
from .access import MODES,current_access_mode,tool_is_allowed
from .config import CONFIG_FILE,load_config,update_config
from .memory import add_note,clear_notes,delete_note,list_notes,search_notes
from .providers import BUILTIN_PROVIDERS,configured_provider,validate_provider
from .setup_menu import CancelSetup, choose
from .safety import EmergencyStop, emergency_stop,is_stopped,resume,require_running,stop_token,supervised


def _hidden_secret(prompt):
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        try:
            value = getpass.getpass(prompt)
        except getpass.GetPassWarning:
            raise ValueError("Hidden input unavailable; use a private interactive terminal.") from None
        except EOFError:
            raise ValueError("Secret entry cancelled.") from None
    if not value or any(not 33 <= ord(c) <= 126 for c in value):
        raise ValueError("Credential must contain only printable non-space ASCII characters.")
    return value


def _confirmed(prompt: str, *, allow_yes: bool = False) -> bool:
    """Closing input at a confirmation prompt declines the pending change."""
    try:
        answer = input(prompt).strip().casefold()
    except EOFError:
        return False
    return answer == "y" or (allow_yes and answer == "yes")


def _display_text(value: str) -> str:
    """Render untrusted text without terminal control-sequence injection."""
    return "".join(
        char if char in ("\n", "\t") or (ord(char) >= 32 and not 127 <= ord(char) <= 159)
        else f"\\x{ord(char):02x}"
        for char in str(value)
    )


def _parser():
    p=argparse.ArgumentParser(prog="notx",description=__description__)
    sub=p.add_subparsers(dest="command")
    sub.add_parser("status",help="Show local configuration and stop status")
    sub.add_parser("doctor",help="Check local environment and configuration")
    env=sub.add_parser("env",help="Show detected host tools, compatibility and storage"); env.add_argument("--verify",action="store_true",help="probe installed runtime versions")
    install=sub.add_parser("install",help="Install an allowlisted host dependency after approval"); install.add_argument("tool",choices=("git","python","adb","curl","ffmpeg"))
    project = sub.add_parser("project-install", help="Install and verify an offline wheel inside the workspace .venv")
    project.add_argument("wheel")
    project.add_argument("--sha256", required=True)
    verify = sub.add_parser("project-verify", help="Verify a local distribution and project requirements without reinstalling")
    verify.add_argument("distribution")
    verify.add_argument("version")
    setup = sub.add_parser("setup", help="Run first-time setup")
    setup.add_argument("--line", action="store_true", help="Use numbered choices instead of arrow keys")
    acc=sub.add_parser("acc",help="View or change access profile"); acc.add_argument("mode",nargs="?",choices=tuple(MODES)); acc.add_argument("--allow-tool"); acc.add_argument("--revoke-tool")
    model=sub.add_parser("model",help="View or configure an AI provider")
    model.add_argument("--provider",choices=BUILTIN_PROVIDERS); model.add_argument("--name",help="Model identifier")
    model.add_argument("--base-url",default=""); model.add_argument("--verify",action="store_true",help="verify the configured provider and model with one small request")
    files = sub.add_parser("model-file", help="Manage verified local GGUF copies (no downloads)")
    operations = files.add_subparsers(dest="operation", required=True)
    operations.add_parser("inspect", help="Read model header and estimate host resources").add_argument("file")
    add = operations.add_parser("import")
    add.add_argument("file")
    add.add_argument("--sha256", required=True)
    add.add_argument("--license", required=True, help="Operator-reviewed license reference")
    operations.add_parser("remove").add_argument("sha256")
    profiles = sub.add_parser("profile", help="Manage saved provider settings without making requests")
    ps = profiles.add_subparsers(dest="action", required=True)
    ps.add_parser("list")
    for action in ("save", "use", "remove"):
        ps.add_parser(action).add_argument("name")
    mem=sub.add_parser("memory",help="Manage local notes"); mem.add_argument("action",nargs="?",choices=("list","add","search","delete","clear"),default="list"); mem.add_argument("text",nargs="*")
    sub.add_parser("tools",help="List registered tools")
    approval=sub.add_parser("approval",help="Configure routine action approval policy"); approval.add_argument("mode",nargs="?",choices=("always-ask","always-approval"))
    policy = sub.add_parser("policy", help="Scope objective tools independently of the access profile")
    policy.add_argument("mode", nargs="?", choices=("suggest", "ask", "trusted"))
    policy.add_argument("--root", help="Existing workspace trusted only for reading files and listing directories")
    soul=sub.add_parser("soul",help="View the active SOUL.md identity file"); soul.add_argument("action",nargs="?",choices=("show","path","edit"),default="show")
    skills=sub.add_parser("skills",help="Manage local SKILL.md instruction packs"); skills.add_argument("action",nargs="?",choices=("list","inspect","install","remove"),default="list"); skills.add_argument("target",nargs="?"); skills.add_argument("--subdir",default=""); skills.add_argument("--revision", default="", help="Pin a GitHub skill to its full commit SHA")
    terminal=sub.add_parser("terminal",help="Run one command after confirmation"); terminal.add_argument("shell_command",nargs=argparse.REMAINDER)
    run=sub.add_parser("run",aliases=["start","chat"],help="Run the persistent interactive NotX terminal agent")
    run.add_argument("--objective", help="Execute one objective and return its exit status")
    run.add_argument("--expect-text", nargs=2, metavar=("PATH", "SHA256"),
                     help="For one objective, verify the final UTF-8 file text (LF line endings) against this digest")
    run.add_argument("--conversation", help="Reopen an existing conversation by ID")
    run.add_argument("--project", default="", help="Associate a new conversation with a project ID")
    mobile=sub.add_parser("mobile",help="Inspect and control an authorized Android device through ADB"); mobile.add_argument("action",choices=("devices","info","tap","text","key")); mobile.add_argument("args",nargs="*")
    gateway=sub.add_parser("gateway",help="Start the local authenticated API"); gateway.add_argument("--host",default="127.0.0.1"); gateway.add_argument("--port",type=int,default=8765)
    token_group = gateway.add_mutually_exclusive_group()
    token_group.add_argument("--configure-token", action="store_true",
                             help="Set or rotate the bearer token using hidden input, then exit")
    token_group.add_argument("--show-token", action="store_true",
                             help="Explicitly display the local bearer token for connecting a trusted Web UI")
    sub.add_parser("stop",help="Emergency-stop NotX requests")
    sub.add_parser("resume",help="Resume NotX after two confirmations")
    sub.add_parser("update",help="Show source update instructions")
    return p


def _setup(*, line=False):
    """Run the interactive, section-based setup wizard.

    Arrow-key navigation is enabled on real terminals (including Termux). The
    numbered linear flow remains available for scripts and non-interactive use.
    """
    from .environment import detect_environment

    interactive = (
        not line
        and sys.stdin.isatty()
        and sys.stdout.isatty()
        and os.environ.get("TERM") != "dumb"
    )
    print("NotX — You Set the Goal. I'll Find My Path.")
    if interactive:
        return _interactive_setup()
    return _setup_linear(line=line)


def _setup_linear(*, line=False):
    """Backward-compatible numbered setup for redirected/non-TTY sessions."""
    from .environment import detect_environment

    env = detect_environment()
    print(f"Python {env['python_version']} | {env['system']} {env['machine']} | "
          f"Package manager: {env['package_manager'] or 'not detected'}")
    missing = [name for name, present in env["available"].items() if not present]
    if missing:
        print("Tools unavailable on PATH: " + ", ".join(missing))
        print("For optional installation, use notx install TOOL and review its approval prompt.")
    mode = choose("Access profile [standard/custom/full] (standard):", tuple(MODES), default="standard", line=line)
    if mode not in MODES:
        print("Invalid access profile.", file=sys.stderr)
        return 2
    custom_tools = _collect_access_tools(mode)
    if custom_tools is None:
        return 2
    if mode == "full" and not _confirm_full_access():
        mode = "standard"
    provider_update = _collect_provider_settings(line=line) if input("Configure an AI provider now? [y/N] ").strip().lower() == "y" else None
    if provider_update is False:
        return 2
    _save_setup_sections(mode=mode, custom_tools=custom_tools, provider_update=provider_update)
    _print_setup_complete()
    return 0


def _collect_access_tools(mode):
    if mode not in MODES:
        return None
    if mode != "custom":
        return []
    supported_tools = (
        "terminal", "mobile", "web", "list_directory", "read_text_file",
        "write_text_file", "inspect_environment", "install_dependency",
        "list_installed_skills", "read_installed_skill", "install_github_skill",
    )
    print("Custom tools:", ", ".join(supported_tools))
    requested = input("Allow tools (comma-separated; blank means no extra grants): ").strip()
    custom_tools = sorted({item.strip() for item in requested.split(",") if item.strip()})
    unknown = sorted(set(custom_tools) - set(supported_tools))
    if unknown:
        print("Unknown custom tool(s): " + ", ".join(unknown), file=sys.stderr)
        return None
    return custom_tools


def _confirm_full_access():
    print("WARNING: Full System enables the terminal command interface. High-risk actions still require explicit approval.")
    return input("Enable Full System mode? [y/N] ").strip().lower() == "y"


def _collect_provider_settings(*, line=False):
    print("Providers:", ", ".join(BUILTIN_PROVIDERS))
    name = choose("Provider:", tuple(BUILTIN_PROVIDERS), line=line)
    model = input("Model identifier: ").strip()
    base = input("API base URL (required for custom; optional otherwise): ").strip()
    try:
        settings = validate_provider(name, model, base)
    except ValueError as exc:
        print(f"Provider settings were not changed: {exc}", file=sys.stderr)
        return False
    try:
        key = "" if settings.name == "local" else _hidden_secret("API key (hidden input): ")
    except (EOFError, KeyboardInterrupt, ValueError) as exc:
        print(f"\nProvider setup cancelled: {exc}", file=sys.stderr)
        return False
    if settings.name != "local" and not key.strip():
        print("Provider setup cancelled; hosted provider API key cannot be empty.", file=sys.stderr)
        return False
    return {
        "name": settings.name,
        "model": settings.model,
        "base_url": settings.base_url,
        "api_key": key,
    }


def _save_setup_sections(*, mode=None, custom_tools=None, provider_update=None):
    def save_setup(current):
        if mode is not None:
            access = current.setdefault("access", {})
            if not isinstance(access, dict):
                raise ValueError("Access configuration must be a JSON object.")
            access["mode"] = mode
            access["allowed_tools"] = custom_tools if mode == "custom" else []
        if provider_update is not None:
            current["provider"] = provider_update
    update_config(save_setup)


def _interactive_setup():
    """Hermes-inspired section menu implemented with NotX-native configuration APIs."""
    from .environment import detect_environment

    env = detect_environment()
    while True:
        current = load_config()
        provider = configured_provider(current)
        mode = current.get("access", {}).get("mode", "standard")
        print()
        print("┌──────────────────────────────────────────────────────────────┐")
        print("│                    NOTX SETUP                                 │")
        print("├──────────────────────────────────────────────────────────────┤")
        print(f"│ Platform: {env['system']} {env['machine']}  | Python {env['python_version']}")
        print(f"│ Access: {mode:<12} | Provider: {provider.name or 'none'}")
        print(f"│ Model: {(provider.model or 'not configured')[:45]:<45} │")
        print("└──────────────────────────────────────────────────────────────┘")
        print("Configure one section at a time. Existing settings are shown as defaults.")
        sections = (
            "Quick start",
            "AI provider & model",
            "Access profile & permissions",
            "Environment & diagnostics",
            "Finish setup",
        )
        try:
            selected = choose("Select a setup section:", sections, default="Quick start")
        except CancelSetup:
            print("Setup closed. Existing saved configuration was preserved.")
            return 1

        if selected == "Finish setup":
            _print_setup_complete()
            return 0
        if selected == "AI provider & model":
            result = _collect_provider_settings()
            if result is not False:
                _save_setup_sections(provider_update=result)
                print("Provider and model settings saved.")
            continue
        if selected == "Access profile & permissions":
            mode = choose(
                "Choose an access profile:",
                tuple(MODES),
                default=current.get("access", {}).get("mode", "standard"),
            )
            if mode == "full" and not _confirm_full_access():
                print("Full System was not enabled.")
                continue
            tools = _collect_access_tools(mode)
            if tools is None:
                continue
            _save_setup_sections(mode=mode, custom_tools=tools)
            print(f"Access profile saved: {mode}.")
            continue
        if selected == "Environment & diagnostics":
            _show_setup_diagnostics(env)
            continue
        if selected == "Quick start":
            current = load_config()
            current_mode = current.get("access", {}).get("mode", "standard")
            mode = choose("Access profile:", tuple(MODES), default=current_mode)
            if mode == "full" and not _confirm_full_access():
                mode = "standard"
            tools = _collect_access_tools(mode)
            if tools is None:
                continue
            provider_update = None
            if input("Configure or change the AI provider now? [y/N] ").strip().lower() in ("y", "yes"):
                provider_update = _collect_provider_settings()
                if provider_update is False:
                    continue
            _save_setup_sections(mode=mode, custom_tools=tools, provider_update=provider_update)
            print("Quick start settings saved.")
            continue


def _show_setup_diagnostics(env=None):
    from .environment import detect_environment
    env = env or detect_environment()
    print()
    print("ENVIRONMENT")
    print(f"  Python: {env['python_version']} ({'supported' if env['python_supported'] else 'unsupported'})")
    print(f"  Platform: {env['system']} {env['machine']} "
          f"({'supported' if env['architecture_supported'] else 'check compatibility'})")
    print(f"  Package manager: {env['package_manager'] or 'not detected'}")
    for name, present in env["available"].items():
        print(f"  {'✓' if present else '·'} {name}: {'available' if present else 'not found'}")
    print()
    print("NOTX HEALTH CHECKS")
    from .doctor import run_diagnostics
    for name, ok, detail in run_diagnostics():
        print(f"  {'✓' if ok else '!'} {name}: {detail}")
    input("\nPress Enter to return to setup...")


def _print_setup_complete():
    current = load_config()
    provider = configured_provider(current)
    print()
    print("NotX setup summary")
    print(f"  Configuration: {CONFIG_FILE}")
    print(f"  Access profile: {current.get('access', {}).get('mode', 'standard')}")
    print(f"  Provider: {provider.name}")
    print(f"  Model: {provider.model or 'not configured'}")
    print()
    print("Next steps:")
    print("  notx doctor")
    print("  notx model --verify")
    print("  notx skills")
    print("  notx run")

@supervised
def _chat_turn(store, conversation_id, text, history, expect_text):
    from .agent import run_objective
    from .execution_journal import record_execution

    require_running()
    message = store.append_message(conversation_id, "user", text)
    with record_execution(conversation_id, message["id"]) as journal:
        options = {"expect_text": expect_text} if expect_text is not None else {}
        answer = run_objective(text, list(history), **options)
    require_running()
    store.append_message(conversation_id, "assistant", answer)
    require_running()
    print("\nNotX> " + _display_text(answer))
    if journal.outcomes:
        print("Observed tool results:\n" + journal.summary())
    return answer


def _chat(conversation_id=None, project_id="", *, objective=None, expect_text=None):
    require_running()
    from . import conversations as store

    if expect_text is not None and objective is None:
        raise ValueError("--expect-text requires --objective.")
    if objective is not None and not objective.strip():
        raise ValueError("Objective cannot be empty.")
    if conversation_id:
        conversation = store.get_conversation(conversation_id)
        if project_id and conversation["project_id"] != project_id:
            raise ValueError("The requested conversation belongs to a different project.")
        project_id = conversation["project_id"]
    else:
        conversation_id = store.create_conversation(project_id=project_id)

    def load_history(identifier):
        saved = store.get_conversation(identifier)["messages"]
        return [
            {"role": item["role"], "content": item["content"]}
            for item in saved if item["role"] in ("user", "assistant")
        ][-12:]

    history = load_history(conversation_id)
    print(f"NotX chat started. Conversation: {conversation_id}")
    if objective is None:
        print("Type /exit to quit; /clear starts a new conversation and keeps the old one.")
    while True:
        try:
            text = input("\nYou> ").strip() if objective is None else objective
        except (EOFError, KeyboardInterrupt):
            print("\nChat closed.")
            return 0
        if objective is None and text == "/exit":
            return 0
        if objective is None and text == "/clear":
            conversation_id = store.create_conversation(project_id=project_id)
            history = []
            print(f"Started a new conversation: {conversation_id}")
            continue
        if not text:
            continue
        try:
            answer = _chat_turn(store, conversation_id, text, history, expect_text)
            history.extend([{"role": "user", "content": text}, {"role": "assistant", "content": answer}])
            if objective is not None:
                return 0
            history = history[-12:]
        except EmergencyStop as exc:
            print(str(exc), file=sys.stderr)
            return 130
        except (RuntimeError,ValueError) as exc:
            print("NotX error: " + _display_text(str(exc)), file=sys.stderr)
            if is_stopped(): return 130
            if objective is not None: return 2


def main(argv=None):
    p=_parser(); args=p.parse_args(argv)
    if args.command is None: p.print_help(); return 0
    try:
        if args.command=="setup":
            try:
                return _setup(line=args.line)
            except (CancelSetup, EOFError, KeyboardInterrupt):
                print("Setup cancelled.", file=sys.stderr)
                return 1
        if args.command=="env":
            from .environment import detect_environment, verify_dependency
            result = detect_environment()
            if args.verify:
                result["verification"] = {
                    name: verify_dependency(name) for name, present in result["available"].items() if present
                }
            print(json.dumps(result, indent=2))
            compatible = result["python_supported"] and result["architecture_supported"] and result["storage"]["sufficient_for_core"]
            verification_ok = (
                not args.verify
                or all(item.get("verified") is True for item in result["verification"].values())
            )
            return 0 if compatible and verification_ok else 1
        if args.command == "project-verify":
            from .project_packages import verify_project
            print(json.dumps(verify_project(args.distribution, args.version), indent=2))
            return 0
        if args.command == "project-install":
            from .project_packages import install_wheel
            from pathlib import Path
            print(json.dumps(install_wheel(Path(args.wheel), args.sha256), indent=2))
            return 0
        if args.command=="install":
            from .environment import install_dependency
            result = install_dependency(args.tool)
            print(json.dumps(result, indent=2)); return 0 if not result.get("cancelled") else 1
        if args.command=="doctor":
            from .doctor import run_diagnostics
            failed=False
            for name,ok,detail in run_diagnostics():
                marker="OK" if ok else "CHECK"
                print(f"[{marker}] {name}: {detail}")
                failed=failed or not ok
            return 1 if failed else 0
        if args.command=="status":
            cfg=load_config()
            provider = configured_provider(cfg)
            safe={"config_file":str(CONFIG_FILE),"access_mode":cfg["access"].get("mode","standard"),
                  "provider":provider.name,"model":provider.model,
                  "memory_enabled":cfg["memory"].get("enabled",True),"emergency_stop":is_stopped(),"approval_mode":cfg.get("approval",{}).get("mode","always_ask")}
            print(json.dumps(safe,indent=2)); return 0
        if args.command=="acc":
            grants = {"terminal", "mobile", "web", "list_directory", "read_text_file", "write_text_file",
                      "inspect_environment", "install_dependency", "list_installed_skills",
                      "read_installed_skill", "install_github_skill"}
            for tool in (args.allow_tool, args.revoke_tool):
                if tool is not None and tool not in grants:
                    raise ValueError("Unknown tool. Available tools: " + ", ".join(sorted(grants)))
            if args.mode or args.allow_tool or args.revoke_tool:
                def change_access(current):
                    access = current["access"]
                    if not isinstance(access, dict):
                        raise ValueError("Access configuration must be a JSON object.")
                    if args.mode:
                        access["mode"] = args.mode
                        if args.mode != "custom":
                            access["allowed_tools"] = []
                    allowed = access["allowed_tools"]
                    if not isinstance(allowed, list) or not all(isinstance(t, str) for t in allowed):
                        raise ValueError("Access tool permissions are malformed.")
                    if args.allow_tool:
                        if access["mode"] != "custom":
                            raise ValueError("Switch to Custom access first: notx acc custom")
                        if args.allow_tool not in allowed:
                            allowed.append(args.allow_tool)
                    if args.revoke_tool:
                        access["allowed_tools"] = [t for t in allowed if t != args.revoke_tool]
                update_config(change_access)
            cfg=load_config()
            mode=current_access_mode()
            print(f"Access profile: {mode}\n{MODES[mode]}")
            print("Allowed tools: "+(", ".join(cfg["access"].get("allowed_tools",[])) or "none"))
            return 0
        if args.command == "profile":
            from . import provider_profiles
            if args.action == "list":
                print(json.dumps(provider_profiles.names()))
            else:
                provider_profiles.change(args.action, args.name)
                print("Provider profile updated.")
            return 0
        if args.command == "model-file":
            from .model_files import import_model, inspect_model, remove_model
            from pathlib import Path
            if args.operation == "inspect":
                print(json.dumps(inspect_model(Path(args.file)), indent=2))
            elif args.operation == "import":
                print(json.dumps(import_model(Path(args.file), args.sha256, args.license), indent=2))
            else:
                remove_model(args.sha256)
                print("Managed copy removed.")
            return 0
        if args.command=="model":
            if not args.provider:
                current=load_config()
                if args.verify:
                    from .providers import verify_provider
                    print(json.dumps(verify_provider(current), indent=2))
                    return 0
                provider = configured_provider(current)
                print(_display_text(f"Provider: {provider.name}\nModel: {provider.model or 'not configured'}\nBase URL: {provider.base_url or 'default'}"))
                return 0
            if not args.name: print("--name is required.",file=sys.stderr); return 2
            settings=validate_provider(args.provider,args.name,args.base_url)
            key="" if settings.name=="local" else _hidden_secret("API key (hidden input): ")
            update_config(lambda cfg: cfg.update({"provider": {
                "name": settings.name, "model": settings.model,
                "base_url": settings.base_url, "api_key": key or "",
            }}))
            print(f"Saved {settings.name} provider settings for {settings.model}.")
            if args.verify:
                from .providers import verify_provider
                print(json.dumps(verify_provider(), indent=2))
            return 0
        if args.command=="memory":
            if args.action=="add":
                note=" ".join(args.text).strip()
                if not note: print("Usage: notx memory add <text>",file=sys.stderr); return 2
                add_note(note); print("Note saved locally.")
            elif args.action=="search":
                query=" ".join(args.text).strip()
                if not query: print("Usage: notx memory search <text>",file=sys.stderr); return 2
                notes=search_notes(query)
                if not notes: print("No matching notes.")
                for note in notes: print(f"- {_display_text(note['text'])} ({_display_text(note['created_at'])})")
            elif args.action=="delete":
                if len(args.text)!=1 or not args.text[0].isdigit():
                    print("Usage: notx memory delete <number>",file=sys.stderr); return 2
                index = int(args.text[0])
                notes = list_notes()
                if not 1 <= index <= len(notes):
                    raise ValueError("Memory note not found.")
                expected = notes[index - 1]
                print("Selected note:", ascii(expected["text"]))
                if not _confirmed("Delete this memory note? [y/N] "):
                    print("Cancelled."); return 1
                removed=delete_note(index, expected=expected)
                print("Deleted: "+_display_text(removed["text"]))
            elif args.action=="clear":
                if not _confirmed("Delete ALL saved memory notes? [y/N] "):
                    print("Cancelled."); return 1
                print(f"Deleted {clear_notes()} memory notes.")
            else:
                notes=list_notes()
                if not notes: print("No saved notes.")
                for i,note in enumerate(notes,1): print(f"{i}. {_display_text(note['text'])} ({_display_text(note['created_at'])})")
            return 0
        if args.command=="tools":
            from .tool_runtime import available_tools
            print(json.dumps(available_tools(load_config()),indent=2)); return 0
        if args.command == "policy":
            from .approvals import objective_policy, set_objective_policy
            if args.mode:
                set_objective_policy(args.mode, args.root)
            print("Objective policy: " + objective_policy(load_config()))
            return 0
        if args.command=="approval":
            from .approvals import approval_mode, set_approval_mode
            if args.mode:
                mode = args.mode.replace("-", "_")
                if mode == "always_approval" and not _confirmed("Enable Always Approval for routine actions? High-risk actions will still require approval. [y/N] ", allow_yes=True):
                    print("Approval policy unchanged."); return 1
                set_approval_mode(mode)
            print("Approval mode: " + approval_mode(load_config()))
            print("High- and critical-risk actions always require explicit approval.")
            return 0
        if args.command=="soul":
            from .soul import read_soul, soul_path, write_local_soul
            if args.action == "path":
                print(soul_path())
            elif args.action == "edit":
                print("Enter SOUL.md content. A line containing only . finishes editing; Ctrl+C cancels.")
                lines = []
                try:
                    while True:
                        line = input()
                        if line == ".":
                            break
                        lines.append(line)
                except (EOFError, KeyboardInterrupt):
                    print("\nSOUL edit cancelled; existing content was not changed.")
                    return 1
                content = "\n".join(lines).strip()
                if not content:
                    print("SOUL content cannot be empty.", file=sys.stderr)
                    return 2
                if not _confirmed("Save this SOUL.md to the local NotX configuration? [y/N] "):
                    print("SOUL edit cancelled; existing content was not changed.")
                    return 1
                print("Saved local SOUL.md: " + str(write_local_soul(content)))
            else:
                print(_display_text(read_soul()) or "No SOUL.md found.")
            return 0
        if args.command=="skills":
            from .skills import inspect_skill, install_github_skill, install_local_skill, list_skills, remove_skill
            if args.action == "list":
                found = list_skills()
                if not found: print("No valid local skills installed.")
                for item in found: print("- " + item["name"] + ": " + item["path"])
                return 0
            if not args.target:
                print("Usage: notx skills " + args.action + " <path-or-name>", file=sys.stderr); return 2
            if args.action == "inspect":
                item = inspect_skill(args.target); print("SHA-256:", item["sha256"]); print(_display_text(item["content"])); return 0
            if args.action == "install":
                from .approvals import request_approval
                remote = args.target.startswith("https://")
                action = ("Download and install SKILL.md from " if remote else "Install local skill from ") + args.target + " (skill code is not executed)"
                if args.revision:
                    if not remote: raise ValueError("--revision requires a GitHub source.")
                    action += " at revision " + args.revision
                if not request_approval(action, "high" if remote else "medium", config=load_config()):
                    print("Cancelled."); return 1
                if remote:
                    target = install_github_skill(args.target, subdirectory=args.subdir, revision=args.revision, approved=True)
                else:
                    target = install_local_skill(args.target, approved=True)
                print("Installed skill: " + str(target)); return 0
            if args.action == "remove":
                from .approvals import request_approval
                if not request_approval("Remove installed skill " + args.target, "high", config=load_config()):
                    print("Cancelled."); return 1
                remove_skill(args.target, approved=True); print("Skill removed."); return 0
            return 0
        if args.command=="terminal":
            require_running()
            cfg=load_config()
            if not tool_is_allowed(cfg, "terminal"):
                print("Terminal access is disabled. Use Full System access or allow it explicitly in Custom access.",file=sys.stderr)
                return 2
            command=args.shell_command
            if command and command[0]=="--": command=command[1:]
            if not command: print("Usage: notx terminal -- <command>",file=sys.stderr); return 2
            print("Command:",_display_text(shlex.join(command)))
            from .approvals import request_approval
            if not request_approval("Execute terminal command: " + shlex.join(command), "high", config=load_config()): print("Cancelled."); return 1
            from .terminal import run_command
            return run_command(command, confirmed=True)
        if args.command in ("run", "start", "chat"):
            if args.objective is not None or args.expect_text is not None:
                return _chat(args.conversation, args.project, objective=args.objective, expect_text=args.expect_text)
            return _chat(args.conversation, args.project)
        if args.command == "mobile":
            from . import mobile as mobile_tools
            if args.action == "devices":
                if args.args: print("Usage: notx mobile devices", file=sys.stderr); return 2
                print(json.dumps(mobile_tools.list_devices(), indent=2)); return 0
            if args.action == "info":
                if len(args.args) != 1: print("Usage: notx mobile info SERIAL", file=sys.stderr); return 2
                print(json.dumps(mobile_tools.device_info(args.args[0]), indent=2)); return 0
            if args.action == "tap":
                if len(args.args) != 3: print("Usage: notx mobile tap SERIAL X Y", file=sys.stderr); return 2
                result = mobile_tools.tap(args.args[0], int(args.args[1]), int(args.args[2]))
            elif args.action == "text":
                if len(args.args) < 2: print("Usage: notx mobile text SERIAL TEXT", file=sys.stderr); return 2
                result = mobile_tools.type_text(args.args[0], " ".join(args.args[1:]))
            elif args.action == "key":
                if len(args.args) != 2: print("Usage: notx mobile key SERIAL KEY", file=sys.stderr); return 2
                result = mobile_tools.press_key(args.args[0], args.args[1])
            print(result)
            return 1 if result == "Cancelled." else 0
        if args.command=="gateway":
            if args.show_token:
                def ensure_gateway_token(cfg):
                    section = cfg.setdefault("gateway", {})
                    if not isinstance(section, dict):
                        raise ValueError("Gateway configuration must be a JSON object.")
                    section["api_token"] = section.get("api_token") or __import__("secrets").token_urlsafe(32)
                token = update_config(ensure_gateway_token)["gateway"]["api_token"]
                print("Gateway bearer token (shown only because --show-token was requested; keep private):")
                print(token)
                return 0
            if args.configure_token:
                try:
                    token = _hidden_secret("New gateway token (hidden; at least 32 characters): ")
                except KeyboardInterrupt:
                    print("Token unchanged.", file=sys.stderr)
                    return 130
                if len(token) < 32:
                    raise ValueError("Use at least 32 printable non-space ASCII characters.")
                def rotate_token(cfg):
                    section = cfg.get("gateway")
                    if not isinstance(section, dict):
                        raise ValueError("Gateway configuration must be a JSON object.")
                    section["api_token"] = token
                update_config(rotate_token)
                print("Gateway token saved.")
                return 0
            from .gateway import serve
            serve(args.host,args.port); return 0
        if args.command=="stop": emergency_stop(); print("NotX emergency stop enabled. New chat/API requests are blocked."); return 0
        if args.command=="resume":
            token = stop_token()
            if token is None: print("NotX is not stopped."); return 0
            if not (_confirmed("Are you sure you want to resume NotX? [y/N] ")
                    and _confirmed("Second confirmation: resume NotX now? [y/N] ")):
                print("Still stopped.")
                return 1
            if not resume(expected_token=token):
                print("A newer emergency stop was issued. NotX remains stopped."); return 1
            print("NotX resumed."); return 0
        if args.command=="update":
            print("To update source: git pull, then reinstall with python -m pip install -e '.[dev]'.")
            return 0
    except sqlite3.Error:
        print("Conversation database unavailable. Check storage and backup integrity.", file=sys.stderr)
        return 2
    except (RuntimeError,ValueError,OSError) as exc:
        print("NotX error: " + _display_text(str(exc)),file=sys.stderr); return 2
    return 0

if __name__=="__main__": raise SystemExit(main())
