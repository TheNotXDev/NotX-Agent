"""Local environment diagnostics; does not make network requests."""
from __future__ import annotations

import platform
import sys
import tempfile

from .config import CONFIG_DIR, CONFIG_FILE, load_config
from .safety import is_stopped


def run_diagnostics() -> list[tuple[str, bool, str]]:
    checks: list[tuple[str, bool, str]] = []
    checks.append(("Python", sys.version_info >= (3, 11), platform.python_version()))
    checks.append(("Platform", True, f"{platform.system()} {platform.machine()}"))
    try:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=CONFIG_DIR, prefix=".notx-doctor-", delete=True) as probe:
            probe.write(b"ok")
            probe.flush()
        checks.append(("Config directory", True, str(CONFIG_DIR)))
    except OSError as exc:
        checks.append(("Config directory", False, str(exc)))
    try:
        cfg = load_config()
        checks.append(("Configuration", True, str(CONFIG_FILE)))
        from .providers import configured_provider
        try:
            provider = configured_provider(cfg)
        except RuntimeError as exc:
            checks.append(("AI provider", False, str(exc)))
        else:
            detail = ("not configured (optional; run: notx model)" if provider.name == "none"
                      else f"{provider.name} (configured; not network-tested)")
            checks.append(("AI provider", True, detail))
    except (RuntimeError, OSError, ValueError):
        checks.append(("Configuration", False, "Cannot read a valid local configuration."))
    stopped = is_stopped()
    checks.append(("Emergency stop", not stopped, "stopped" if stopped else "not stopped"))
    try:
        from .soul import soul_path, read_soul
        soul = read_soul()
        checks.append(("SOUL.md", True, f"{soul_path()} ({len(soul)} characters)"))
    except UnicodeError:
        checks.append(("SOUL.md", False, "SOUL.md must contain valid UTF-8."))
    except RuntimeError as exc:
        checks.append(("SOUL.md", False, str(exc)))
    try:
        from .skills import list_skills
        checks.append(("Skills", True, f"{len(list_skills())} valid local skill(s)"))
    except OSError as exc:
        checks.append(("Skills", False, str(exc)))
    return checks
