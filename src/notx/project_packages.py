"""Operator-approved, offline wheel installation into the workspace's .venv."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

from .approvals import request_approval
from .config import load_config
from .safety import EmergencyStop, require_running, run_managed_process, supervised
from .tool_runtime import workspace_root

MAX_WHEEL_BYTES = 256 * 1024 * 1024
_PROBE = """
import importlib.metadata as m, json, pathlib, sys
expected = pathlib.Path(sys.argv[1]).resolve()
if pathlib.Path(sys.prefix).resolve() != expected or sys.prefix == sys.base_prefix:
    raise SystemExit(2)
try:
    d = m.distribution(sys.argv[2])
except m.PackageNotFoundError:
    print('null')
else:
    print(json.dumps(d.version if pathlib.Path(d.locate_file('')).resolve().is_relative_to(expected) else None))
"""


def _run(argv, timeout, failure="Project environment command failed"):
    require_running()
    outcome = run_managed_process(list(map(str, argv)), timeout=timeout, capture_output=True, max_output_bytes=4096)
    if outcome["stopped"]:
        raise EmergencyStop("Project installation interrupted.")
    if outcome["timed_out"] or outcome["exit_code"]:
        raise RuntimeError(f"{failure} (exit {outcome['exit_code']}).")
    require_running()
    return outcome["output"].strip()


def _check_target(venv):
    if workspace_root() / ".venv" != venv or venv.resolve() != venv or (
        venv.exists() and not (venv / "pyvenv.cfg").is_file()
    ):
        raise ValueError("Refusing a changed workspace, redirected or non-venv .venv directory.")


def _python(venv):
    return venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def _verify_project(venv, name, expected):
    _check_target(venv)
    version = json.loads(_run([_python(venv), "-I", "-c", _PROBE, venv, name], 15))
    if version != expected:
        raise RuntimeError("Project distribution is missing or has the wrong version.")
    _check_target(venv)
    _run([_python(venv), "-I", "-m", "pip", "--isolated", "--disable-pip-version-check", "check"], 60,
         "Project requirements could not be verified. Supply any missing compatible wheels "
         "with project-install, then run project-verify")
    _check_target(venv)
    require_running()
    return {"distribution": name, "version": version, "venv": str(venv), "verified": True}


@supervised
def verify_project(name: str, expected: str) -> dict:
    """Retry verification without fetching or reinstalling a package."""
    require_running()
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", name) or not expected.strip():
        raise ValueError("Supply the distribution name and expected version.")
    venv = workspace_root() / ".venv"
    _check_target(venv)
    if not venv.exists():
        raise ValueError("This workspace has no .venv to verify.")
    if not request_approval(f"Run the Python interpreter in {venv} to verify {name} {expected}. "
                            "An existing project environment can execute package startup code.",
                            "high", config=load_config()):
        raise PermissionError("Project verification was not approved.")
    return _verify_project(venv, name, expected)


@supervised
def install_wheel(source: Path, digest: str) -> dict:
    """Use a private verified copy; never select a system interpreter as the install target."""
    require_running()
    if not re.fullmatch(r"[0-9a-fA-F]{64}", digest):
        raise ValueError("Supply the expected SHA-256 of the wheel.")
    source = Path(source)
    fields = source.name.split("-")
    if (source.suffix != ".whl" or len(fields) not in (5, 6)
            or not re.fullmatch(r"[\w.]+", fields[0], re.ASCII) or not source.is_file()):
        raise ValueError("Choose an existing, named Python wheel.")
    root = workspace_root()
    venv = root / ".venv"
    _check_target(venv)
    if not request_approval(f"Install {source.name} (SHA-256 {digest}) in {venv}. "
                            "Creates or updates this project environment and may execute package code.",
                            "high", config=load_config()):
        raise PermissionError("Project installation was not approved.")
    with TemporaryDirectory(prefix="notx-wheel-") as directory:
        wheel = Path(directory) / source.name
        hashed = hashlib.sha256()
        with source.open("rb") as inp, wheel.open("xb") as out:
            while chunk := inp.read(1024 * 1024):
                require_running()
                if out.tell() + len(chunk) > MAX_WHEEL_BYTES:
                    raise ValueError("Wheel exceeds the 256 MiB limit.")
                hashed.update(chunk)
                out.write(chunk)
        if hashed.hexdigest() != digest.lower():
            raise ValueError("Wheel SHA-256 mismatch.")
        _check_target(venv)
        if not venv.exists():
            _run([sys.executable, "-I", "-m", "venv", venv], 120)
        python = _python(venv)
        probe = [python, "-I", "-c", _PROBE, venv, fields[0]]
        previous = json.loads(_run(probe, 15))
        _check_target(venv)
        # -I excludes the project working directory from Python's import path.
        _run([python, "-I", "-m", "pip", "--isolated", "--disable-pip-version-check", "--no-input",
              "install", "--prefix", venv, "--no-index", "--no-deps", "--force-reinstall", wheel], 120)
        return {**_verify_project(venv, fields[0], fields[1]), "previous_version": previous}
