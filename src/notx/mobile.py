"""Allowlisted Android device inspection and interaction through ADB."""
from __future__ import annotations

import re
import shutil

from .access import ToolDenied, tool_is_allowed
from .approvals import request_approval
from .config import load_config
from .safety import supervised, EmergencyStop, require_running, run_managed_process

SERIAL_RE = re.compile(r"^[A-Za-z0-9._:-]{1,128}$")
SAFE_TEXT_RE = re.compile(r"^[A-Za-z0-9._@+ -]{1,200}$")
KEY_EVENTS = {
    "HOME": "3", "BACK": "4", "CALL": "5", "ENDCALL": "6",
    "ENTER": "66", "MENU": "82", "POWER": "26",
    "VOLUME_UP": "24", "VOLUME_DOWN": "25",
    "DPAD_UP": "19", "DPAD_DOWN": "20", "DPAD_LEFT": "21", "DPAD_RIGHT": "22",
}


def _adb_path() -> str:
    path = shutil.which("adb")
    if not path:
        raise RuntimeError("ADB is not installed or not on PATH. Run: notx install adb")
    return path


def _authorized() -> dict:
    require_running()
    config = load_config()
    if not tool_is_allowed(config, "mobile"):
        raise ToolDenied("Mobile control is disabled. Enable Full System or grant the mobile tool in Custom access.")
    return config


def list_devices() -> list[dict[str, str]]:
    _authorized()
    try:
        result = run_managed_process([_adb_path(), "devices"], timeout=15, capture_output=True, max_output_bytes=20_000)
    except OSError:
        raise RuntimeError("ADB could not be started. Check the installation and PATH.") from None
    if result["stopped"]:
        raise EmergencyStop("ADB device discovery was terminated by the NotX emergency STOP.")
    if result["timed_out"]:
        raise RuntimeError("ADB device discovery timed out.")
    if result["exit_code"]:
        raise RuntimeError("ADB could not list devices.")
    if result["truncated"]:
        raise RuntimeError("ADB device list was truncated; discovery is incomplete.")
    lines = [line.strip() for line in result["output"].splitlines()]
    try:
        start = lines.index("List of devices attached") + 1
    except ValueError:
        raise RuntimeError("ADB did not return a device table.") from None
    devices = []
    for line in lines[start:]:
        parts = line.strip().split()
        if len(parts) >= 2 and SERIAL_RE.fullmatch(parts[0]) and not line.startswith("adb:"):
            devices.append({"serial": parts[0], "state": parts[1]})
    return devices

def _device(serial: str) -> str:
    if not isinstance(serial, str) or not SERIAL_RE.fullmatch(serial):
        raise ValueError("Invalid ADB device serial.")
    devices = list_devices()
    state = next((item["state"] for item in devices if item["serial"] == serial), None)
    if state != "device":
        raise RuntimeError(f"ADB device {serial} is not authorized and online (state: {state or 'not found'}). Unlock the phone and accept its USB debugging prompt.")
    return serial


def _run(command: list[str], timeout: int = 20) -> str:
    require_running()
    try:
        result = run_managed_process(command, timeout=timeout, capture_output=True, max_output_bytes=20_000)
    except OSError:
        raise RuntimeError("ADB could not be started. Check the installation and PATH.") from None
    if result["stopped"]:
        raise EmergencyStop("ADB command was terminated by the NotX emergency STOP.")
    if result["timed_out"]:
        raise RuntimeError("ADB command timed out.")
    if result["exit_code"]:
        raise RuntimeError("ADB command failed. Check device connection and Android debugging permissions.")
    return result["output"]

@supervised
def device_info(serial: str) -> dict[str, str]:
    _authorized()
    serial = _device(serial)
    adb = _adb_path()
    props = {}
    for key in ("ro.product.manufacturer", "ro.product.model", "ro.build.version.release", "ro.build.version.sdk"):
        props[key] = _run([adb, "-s", serial, "shell", "getprop", key]).strip()
    return {
        "serial": serial,
        "manufacturer": props["ro.product.manufacturer"],
        "model": props["ro.product.model"],
        "android_version": props["ro.build.version.release"],
        "sdk": props["ro.build.version.sdk"],
    }


@supervised
def tap(serial: str, x: int, y: int) -> str:
    config = _authorized()
    serial = _device(serial)
    if any(isinstance(value, bool) or not isinstance(value, int) or value < 0 or value > 20_000 for value in (x, y)):
        raise ValueError("Tap coordinates must be integers between 0 and 20000.")
    if not request_approval(f"Tap Android device {serial} at screen coordinates ({x}, {y})", "high", config=config):
        return "Cancelled."
    _authorized()
    _run([_adb_path(), "-s", serial, "shell", "input", "tap", str(x), str(y)])
    return f"Tap sent to {serial} at ({x}, {y})."


@supervised
def type_text(serial: str, text: str) -> str:
    config = _authorized()
    serial = _device(serial)
    if not isinstance(text, str) or not SAFE_TEXT_RE.fullmatch(text):
        raise ValueError("Text input supports 1–200 basic characters: letters, numbers, spaces, and . _ @ + -. No shell metacharacters.")
    encoded = text.replace(" ", "%s")
    if not request_approval(f"Type text on Android device {serial}: {text}", "high", config=config):
        return "Cancelled."
    _authorized()
    _run([_adb_path(), "-s", serial, "shell", "input", "text", encoded])
    return f"Text input sent to {serial}."


@supervised
def press_key(serial: str, key: str) -> str:
    config = _authorized()
    serial = _device(serial)
    normalized = str(key).strip().upper()
    if normalized not in KEY_EVENTS:
        raise ValueError("Unsupported key. Choose: " + ", ".join(sorted(KEY_EVENTS)))
    if not request_approval(f"Send Android key event {normalized} to device {serial}", "high", config=config):
        return "Cancelled."
    _authorized()
    _run([_adb_path(), "-s", serial, "shell", "input", "keyevent", KEY_EVENTS[normalized]])
    return f"Key event {normalized} sent to {serial}."
