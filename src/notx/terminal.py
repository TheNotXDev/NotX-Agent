"""Confirmed terminal command execution with emergency-stop monitoring."""
from __future__ import annotations
import os,signal,subprocess,time
from .safety import is_stopped

def run_command(command:list[str])->int:
    if not command: raise ValueError("Command cannot be empty.")
    process=subprocess.Popen(command,start_new_session=(os.name=="posix"))
    try:
        while process.poll() is None:
            if is_stopped():
                _terminate(process)
                return 130
            time.sleep(0.2)
        return int(process.returncode or 0)
    except KeyboardInterrupt:
        _terminate(process)
        raise

def _terminate(process:subprocess.Popen)->None:
    try:
        if os.name=="posix": os.killpg(process.pid,signal.SIGTERM)
        else: process.terminate()
    except ProcessLookupError: return
    try: process.wait(timeout=3)
    except subprocess.TimeoutExpired:
        try:
            if os.name=="posix": os.killpg(process.pid,signal.SIGKILL)
            else: process.kill()
        except ProcessLookupError: pass
        process.wait()
