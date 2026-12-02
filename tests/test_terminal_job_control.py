import json
import os
import signal
import shutil
import sys
import time
from pathlib import Path

import pytest

BASH = shutil.which("bash")
HAS_LINUX_BASH = sys.platform.startswith(("linux", "android")) and BASH is not None

@pytest.mark.skipif(os.name != "posix", reason="requires a POSIX controlling terminal")
@pytest.mark.parametrize("action", ["input", "interrupt", "stop"])
def test_terminal_controlling_tty_and_foreground_restoration(tmp_path, action):
    import pty
    import select

    (tmp_path / "config.json").write_text(json.dumps({"access": {"mode": "full"}}))
    child_script = (
        'import time; '
        'tty=open("/dev/tty", "r"); '
        'print("CHILD_READY", flush=True); '
        + ('value=tty.readline().strip(); print("CHILD_VALUE="+value, flush=True)'
           if action == "input" else 'time.sleep(30)')
    )
    wrapper = (
        'import os, sys; from notx.cli import main; '
        'result=main(["terminal", "--", sys.executable, "-c", sys.argv[1]]); '
        'print("RESTORED="+str(os.tcgetpgrp(0)==os.getpgrp()), flush=True); '
        'raise SystemExit(result)'
    )
    pid, master = pty.fork()
    if pid == 0:
        # A test runner started by bash in the background inherits SIG_IGN.
        # The new interactive PTY session must receive terminal interrupts.
        signal.signal(signal.SIGINT, signal.SIG_DFL)
        os.environ["NOTX_HOME"] = str(tmp_path)
        os.environ["PYTHONPATH"] = str(Path(__file__).resolve().parents[1] / "src")
        os.execv(sys.executable, [sys.executable, "-c", wrapper, child_script])

    output = bytearray()
    status = None
    def wait_for(marker):
        deadline = time.monotonic() + 8
        while marker not in output and time.monotonic() < deadline:
            if select.select([master], [], [], 0.1)[0]:
                try:
                    data = os.read(master, 65536)
                except OSError:
                    break
                if not data:
                    break
                output.extend(data)
        assert marker in output, bytes(output)

    try:
        wait_for(b"Type Approve or Cancel")
        os.write(master, b"Approve\n")
        wait_for(b"CHILD_READY\r\n")
        if action == "input":
            os.write(master, b"hello\n")
            wait_for(b"CHILD_VALUE=hello")
        elif action == "interrupt":
            os.write(master, b"\x03")
        else:
            (tmp_path / "STOP").write_text("stop")
        wait_for(b"RESTORED=True")
        _, status = os.waitpid(pid, 0)
        assert os.waitstatus_to_exitcode(status) == (0 if action == "input" else 130)
    finally:
        if status is None:
            try:
                foreground = os.tcgetpgrp(master)
                if foreground > 0 and foreground not in (pid, os.getpgrp()):
                    os.killpg(foreground, signal.SIGKILL)
            except (OSError, ProcessLookupError):
                pass
            try:
                os.kill(pid, signal.SIGKILL)
                os.waitpid(pid, 0)
            except (OSError, ChildProcessError):
                pass
        os.close(master)

@pytest.mark.skipif(not HAS_LINUX_BASH, reason="requires Linux or Android and bash on PATH")
def test_stop_terminates_interactive_shell_foreground_job(tmp_path):
    import pty
    import select

    (tmp_path / "config.json").write_text(json.dumps({"access": {"mode": "full"}}))
    child_pid_file = tmp_path / "child.pid"
    pid, master = pty.fork()
    if pid == 0:
        # A test runner started by bash in the background inherits SIG_IGN.
        # The new interactive PTY session must receive terminal interrupts.
        signal.signal(signal.SIGINT, signal.SIG_DFL)
        os.environ["NOTX_HOME"] = str(tmp_path)
        os.environ["PYTHONPATH"] = str(Path(__file__).resolve().parents[1] / "src")
        os.environ["PS1"] = "NOTX_TEST_PROMPT> "
        os.execv(sys.executable, [sys.executable, "-m", "notx", "terminal", "--", BASH, "--noprofile", "--norc", "-i"])
    foreground = None
    waited = False
    try:
        output = b""
        deadline = time.monotonic() + 8
        while b"Type Approve or Cancel" not in output and time.monotonic() < deadline:
            if select.select([master], [], [], .1)[0]:
                output += os.read(master, 65536)
        assert b"Type Approve or Cancel" in output
        os.write(master, b"Approve\n")
        deadline = time.monotonic() + 8
        while b"NOTX_TEST_PROMPT> " not in output and time.monotonic() < deadline:
            if select.select([master], [], [], .1)[0]:
                output += os.read(master, 65536)
        assert b"NOTX_TEST_PROMPT> " in output
        # Use double quotes around the Python code to keep the path string intact.
        command = f'{sys.executable} -c "import os,time,pathlib; pathlib.Path(\'{child_pid_file}\').write_text(str(os.getpid())); time.sleep(30)"\n'
        os.write(master, command.encode())
        deadline = time.monotonic() + 8
        while not child_pid_file.exists() and time.monotonic() < deadline:
            time.sleep(.05)
        assert child_pid_file.exists()
        foreground = int(child_pid_file.read_text())
        (tmp_path / "STOP").write_text("stop")
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            waited_pid, status = os.waitpid(pid, os.WNOHANG)
            if waited_pid:
                waited = True
                assert os.waitstatus_to_exitcode(status) == 130
                break
            time.sleep(.05)
        assert waited
        # A zombie has stopped running and can remain until its parent reaps it.
        proc = Path(f"/proc/{foreground}/stat")
        try:
            state = proc.read_text().split()[2]
        except FileNotFoundError:
            state = "Z"
        assert state == "Z"
    finally:
        if foreground is not None and foreground > 0:
            try:
                os.killpg(foreground, signal.SIGKILL)
            except ProcessLookupError:
                pass
        if not waited:
            try:
                os.kill(pid, signal.SIGKILL)
                os.waitpid(pid, 0)
            except (OSError, ChildProcessError):
                pass
        os.close(master)

@pytest.mark.skipif(not HAS_LINUX_BASH, reason="requires Linux or Android and bash on PATH")
@pytest.mark.parametrize("stop_while_suspended", [False, True])
def test_terminal_job_can_be_suspended_and_resumed(tmp_path, stop_while_suspended):
    import pty
    import select

    (tmp_path / "config.json").write_text(json.dumps({"access": {"mode": "full"}}))
    pid, master = pty.fork()
    if pid == 0:
        # A test runner started by bash in the background inherits SIG_IGN.
        # The new interactive PTY session must receive terminal interrupts.
        signal.signal(signal.SIGINT, signal.SIG_DFL)
        os.environ["NOTX_HOME"] = str(tmp_path)
        os.environ["PYTHONPATH"] = str(Path(__file__).resolve().parents[1] / "src")
        os.environ["PS1"] = "AUDIT_SHELL> "
        os.execv(BASH, [BASH, "--noprofile", "--norc", "-i"])
    output = bytearray()
    job_group = None
    runner_group = None
    def wait_for(marker, offset=0):
        deadline = time.monotonic() + 5
        while marker not in output[offset:] and time.monotonic() < deadline:
            if select.select([master], [], [], .1)[0]:
                try:
                    output.extend(os.read(master, 65536))
                except OSError:
                    break
        assert marker in output[offset:], bytes(output)
    try:
        wait_for(b"AUDIT_SHELL> ")
        # SIGCONT can arrive during startup or resumption. Avoid re-entering
        # Python's buffered stdout while the main thread emits READY.
        child = (
            'import os,signal,time; '
            'signal.signal(signal.SIGCONT, lambda *args: os.write(1, b"CHILD_RESUMED\\n")); '
            'os.write(1, b"CHILD_READY\\n"); time.sleep(30)'
        )
        import shlex
        command = shlex.join([sys.executable, '-m', 'notx', 'terminal', '--', sys.executable, '-c', child]) + '\n'
        os.write(master, command.encode())
        wait_for(b"Type Approve or Cancel")
        os.write(master, b"Approve\n")
        wait_for(b"CHILD_READY\r\n")
        job_group = os.tcgetpgrp(master)
        runner_pid = int(Path(f"/proc/{job_group}/stat").read_text().split()[3])
        runner_group = os.getpgid(runner_pid)
        offset = len(output)
        os.write(master, b"\x1a")
        wait_for(b"AUDIT_SHELL> ", offset)
        if stop_while_suspended:
            (tmp_path / "STOP").write_text("stop")
        offset = len(output)
        os.write(master, b"fg\n")
        if stop_while_suspended:
            wait_for(b"AUDIT_SHELL> ", offset)
            assert b"CHILD_RESUMED\r\n" not in output[offset:]
        else:
            wait_for(b"CHILD_RESUMED\r\n", offset)
            offset = len(output)
            os.write(master, b"\x03")
            wait_for(b"AUDIT_SHELL> ", offset)
    finally:
        for group in (job_group, runner_group):
            if group and group > 0 and group not in (pid, os.getpgrp()):
                try:
                    os.killpg(group, signal.SIGKILL)
                except ProcessLookupError:
                    pass
        try:
            os.kill(pid, signal.SIGKILL)
            os.waitpid(pid, 0)
        except (OSError, ChildProcessError):
            pass
        os.close(master)
