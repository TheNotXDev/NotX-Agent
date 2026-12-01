"""Host environment inspection and allowlisted dependency installation."""
from __future__ import annotations

import math
import os
import platform
import shutil
import subprocess

from .approvals import request_approval
from .config import load_config
from .safety import require_running

TOOLS = ("git", "python", "adb", "curl", "ffmpeg")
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
        manager = "termux"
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
    available = {name: bool(shutil.which("python" if name == "python" else name)) for name in TOOLS}
    if not available["python"]:
        available["python"] = bool(shutil.which("python3") or shutil.which("py"))
    return {
        "system": platform.system(),
        "release": platform.release(),
        "machine": platform.machine(),
        "termux": termux,
        "package_manager": manager,
        "available": available,
    }


def install_dependency(name: str, *, timeout: int = 600) -> dict:
    """Install one allowlisted package, after approval and without shell/sudo."""
    require_running()
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("Installation timeout must be a finite positive number of seconds.")
    if name not in TOOLS:
        raise ValueError("Unsupported dependency. Choose: " + ", ".join(TOOLS))
    info = detect_environment()
    manager = info["package_manager"]
    if info["available"].get(name):
        return {"installed": False, "already_available": True, "tool": name, "detail": "Already available."}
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
        f"Install {name} using {manager} ({package})",
        "medium",
        config=load_config(),
    ):
        return {"installed": False, "cancelled": True, "tool": name, "detail": "Operator cancelled or approval timed out."}
    require_running()
    try:
        result = subprocess.run(
            command,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"Installation of {name} timed out after {timeout} seconds.") from None
    if result.returncode:
        # Avoid dumping arbitrary package-manager output into chat; callers can inspect the local terminal.
        raise RuntimeError(f"Package manager failed to install {name} (exit code {result.returncode}).")
    refreshed = detect_environment()
    if not refreshed["available"].get(name):
        raise RuntimeError(f"Package manager completed, but {name} is still not detectable on PATH.")
    return {"installed": True, "already_available": False, "tool": name, "detail": f"Installed and detected using {manager}."}
