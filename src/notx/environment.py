"""Host environment inspection and allowlisted dependency installation."""
from __future__ import annotations

import math
import os
import platform
import shutil
import shlex
import sys

from .approvals import request_approval
from .config import load_config
from .safety import supervised, EmergencyStop, require_running, run_managed_process

TOOLS = ("git", "python", "adb", "curl", "ffmpeg")
MIN_FREE_BYTES = 256 * 1024 * 1024
VERSION_ARGS = {"git": ["--version"], "python": ["--version"], "adb": ["version"], "curl": ["--version"], "ffmpeg": ["-version"]}
PACKAGE_NAMES = {
    "termux": {"git": "git", "python": "python", "adb": "android-tools", "curl": "curl", "ffmpeg": "ffmpeg"},
    "apt": {"git": "git", "python": "python3", "adb": "adb", "curl": "curl", "ffmpeg": "ffmpeg"},
    "dnf": {"git": "git", "python": "python3", "adb": "android-tools", "curl": "curl", "ffmpeg": "ffmpeg"},
    "pacman": {"git": "git", "python": "python", "adb": "android-tools", "curl": "curl", "ffmpeg": "ffmpeg"},
    "brew": {"git": "git", "python": "python", "adb": "android-platform-tools", "curl": "curl", "ffmpeg": "ffmpeg"},
    "winget": {"git": "Git.Git", "python": "Python.Python.3.12", "curl": "cURL.cURL", "adb": "Google.PlatformTools", "ffmpeg": "Gyan.FFmpeg.Shared"},
}


def detect_environment() -> dict:
    system = platform.system().lower()
    termux = "com.termux" in os.environ.get("PREFIX", "").lower() or bool(shutil.which("termux-info"))
    if termux:
        manager = "termux" if shutil.which("pkg") else None
    elif system == "windows" and shutil.which("winget"):
        manager = "winget"
    elif system == "darwin" and shutil.which("brew"):
        manager = "brew"
    elif system == "linux":
        manager = next((name for name in ("apt-get", "dnf", "pacman") if shutil.which(name)), None)
        if manager == "apt-get":
            manager = "apt"
    else:
        manager = None
    executable_paths = {}
    available = {}
    for name in TOOLS:
        candidates = ("python", "python3", "py") if name == "python" else (name,)
        executable = next((shutil.which(item) for item in candidates if shutil.which(item)), None)
        executable_paths[name] = executable
        available[name] = executable is not None
    try:
        usage = shutil.disk_usage(os.path.expanduser("~"))
        storage = {
            "path": os.path.expanduser("~"),
            "total_bytes": usage.total,
            "free_bytes": usage.free,
            "sufficient_for_core": usage.free >= MIN_FREE_BYTES,
        }
    except OSError as exc:
        storage = {"path": os.path.expanduser("~"), "error": str(exc), "sufficient_for_core": False}
    return {
        "system": platform.system(),
        "release": platform.release(),
        "machine": platform.machine(),
        "python_version": platform.python_version(),
        "python_supported": sys.version_info >= (3, 11),
        "architecture_supported": platform.machine().lower() in ("x86_64", "amd64", "aarch64", "arm64"),
        "termux": termux,
        "package_manager": manager,
        "available": available,
        "executables": executable_paths,
        "storage": storage,
        "core_minimum_free_bytes": MIN_FREE_BYTES,
        "optional_components": ["adb", "curl", "ffmpeg"],
        "models_downloaded_automatically": False,
    }


def verify_dependency(name: str) -> dict:
    """Verify an allowlisted executable with a bounded, Emergency-STOP-aware probe."""
    if name not in TOOLS:
        raise ValueError("Unsupported dependency. Choose: " + ", ".join(TOOLS))
    require_running()
    info = detect_environment()
    require_running()
    paths = info.get("executables")
    if not isinstance(paths, dict) or name not in paths:
        return {"verified": False, "tool": name, "detail": "Executable path metadata is unavailable."}
    executable = paths[name]
    if not isinstance(executable, str) or not executable.strip() or "\0" in executable:
        return {"verified": False, "tool": name, "detail": "Executable not found on PATH."}
    try:
        result = run_managed_process(
            [executable, *VERSION_ARGS[name]],
            timeout=10,
            capture_output=True,
            max_output_bytes=4096,
        )
    except (OSError, RuntimeError, ValueError) as exc:
        return {"verified": False, "tool": name, "detail": f"Version probe failed: {type(exc).__name__}."}
    if result.get("stopped"):
        return {"verified": False, "tool": name, "detail": "Version probe was interrupted by Emergency STOP."}
    if result.get("timed_out"):
        return {"verified": False, "tool": name, "detail": "Version probe timed out after 10 seconds."}
    require_running()
    output = str(result.get("output", "")).strip().splitlines()
    if result.get("exit_code") != 0 or not output:
        return {"verified": False, "tool": name, "exit_code": result.get("exit_code"), "detail": "Version probe did not return a usable version."}
    return {"verified": True, "tool": name, "path": executable, "version": output[0][:300]}


@supervised
def install_dependency(name: str, *, timeout: int = 600, check_grant=None) -> dict:
    """Install one allowlisted package, after approval and without shell/sudo."""
    require_running()
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("Installation timeout must be a finite positive number of seconds.")
    if name not in TOOLS:
        raise ValueError("Unsupported dependency. Choose: " + ", ".join(TOOLS))
    info = detect_environment()
    require_running()
    manager = info["package_manager"]
    if info["available"].get(name):
        verified = verify_dependency(name)
        require_running()
        if not verified["verified"]:
            raise RuntimeError(f"{name} is present but failed its version check.")
        return {"installed": False, "already_available": True, "verified": True, "tool": name, "version": verified["version"], "detail": "Already installed and verified."}
    if manager is None and info.get("termux"):
        raise RuntimeError("Termux pkg was not found on PATH. Restore the Termux package tools and retry.")
    if manager is None or name not in PACKAGE_NAMES.get(manager, {}):
        raise RuntimeError(f"No supported package mapping for {name} on this environment.")
    package = PACKAGE_NAMES[manager][name]
    if manager == "termux":
        command = ["pkg", "install", "-y", package]
    elif manager == "apt":
        if hasattr(os, "geteuid") and os.geteuid() != 0:
            raise RuntimeError("APT installation needs administrator privileges. Run the package-manager command yourself; NotX will not invoke sudo.")
        command = ["apt-get", "install", "-y", package]
    elif manager == "dnf":
        if hasattr(os, "geteuid") and os.geteuid() != 0:
            raise RuntimeError("DNF installation needs administrator privileges. Run the package-manager command yourself; NotX will not invoke sudo.")
        command = ["dnf", "install", "-y", package]
    elif manager == "pacman":
        if hasattr(os, "geteuid") and os.geteuid() != 0:
            raise RuntimeError("Pacman installation needs administrator privileges. Run the package-manager command yourself; NotX will not invoke sudo.")
        command = ["pacman", "-S", "--noconfirm", package]
    elif manager == "brew":
        command = ["brew", "install", package]
    else:
        command = ["winget", "install", "--id", package, "--exact", "--silent", "--accept-source-agreements", "--accept-package-agreements"]
    if not request_approval(
        f"Install {name} on this host (changes system packages): {shlex.join(command)}",
        "high",
        config=load_config(),
    ):
        return {"installed": False, "cancelled": True, "tool": name, "detail": "Operator cancelled or approval timed out."}
    require_running()
    if check_grant is not None:
        check_grant()
    result = run_managed_process(command, timeout=timeout)
    if result["stopped"]:
        raise EmergencyStop("Installation was terminated by the NotX emergency STOP.")
    if result["timed_out"]:
        raise RuntimeError(f"Installation of {name} timed out after {timeout} seconds.")
    if result["exit_code"]:
        # Avoid dumping arbitrary package-manager output into chat; callers can inspect the local terminal.
        raise RuntimeError(f"Package manager failed to install {name} (exit code {result['exit_code']}).")
    verified = verify_dependency(name)
    require_running()
    if not verified["verified"]:
        raise RuntimeError(f"Package manager completed, but {name} failed post-install verification.")
    return {"installed": True, "already_available": False, "verified": True, "tool": name,
            "version": verified["version"], "detail": f"Installed and verified using {manager}."}
