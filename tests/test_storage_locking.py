import os
import stat
import subprocess
import sys

import pytest

from notx import storage


def test_lock_serializes_processes_and_recovers_after_process_exit(tmp_path):
    path = tmp_path / "counter"
    storage.atomic_write_text(path, "0")
    code = """import sys,time
from pathlib import Path
from notx.storage import file_lock,atomic_write_text
p=Path(sys.argv[1])
for i in range(10):
 with file_lock(p):
  n=int(p.read_text())
  time.sleep(.003)
  atomic_write_text(p,str(n+1))
"""
    workers = [subprocess.Popen([sys.executable, "-c", code, str(path)]) for _ in range(3)]
    try:
        assert all(p.wait(timeout=20) == 0 for p in workers)
    finally:
        for p in workers:
            if p.poll() is None:
                p.kill()
                p.wait()
    assert path.read_text() == "30"
    with pytest.raises(KeyboardInterrupt), storage.file_lock(path):
        raise KeyboardInterrupt
    interrupted = """import os,sys
from pathlib import Path
from notx.storage import file_lock
with file_lock(Path(sys.argv[1])): os._exit(7)
"""
    assert subprocess.run([sys.executable, "-c", interrupted, str(path)], timeout=10).returncode == 7
    assert subprocess.run([sys.executable, "-c", code, str(path)], timeout=15).returncode == 0
    assert path.read_text() == "40"


def test_atomic_write_failed_replace_keeps_original(tmp_path, monkeypatch):
    path = tmp_path / "private"
    storage.atomic_write_text(path, "old")
    if os.name == "posix":
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
    def denied(*args):
        raise OSError("cannot replace")
    monkeypatch.setattr(storage.os, "replace", denied)
    with pytest.raises(OSError, match="cannot replace"):
        storage.atomic_write_text(path, "new")
    assert path.read_text() == "old"
    assert list(tmp_path.iterdir()) == [path]


@pytest.mark.skipif(os.name != "posix", reason="POSIX flock failure simulation")
def test_lock_acquisition_failure_is_not_masked(tmp_path, monkeypatch):
    import fcntl
    def fail(fd, operation):
        if operation == fcntl.LOCK_EX:
            raise InterruptedError("acquisition interrupted")
        raise OSError("unexpected unlock")
    with monkeypatch.context() as patch:
        patch.setattr(fcntl, "flock", fail)
        with pytest.raises(InterruptedError, match="acquisition interrupted"), storage.file_lock(tmp_path / "state"):
            pytest.fail("lock was not acquired")
    with storage.file_lock(tmp_path / "state"):
        pass


def test_windows_failed_lock_acquisition_does_not_unlock(tmp_path, monkeypatch):
    from types import SimpleNamespace

    operations = []
    def locking(fd, mode, length):
        operations.append(mode)
        raise OSError("Windows lock busy")
    # Exercise the Windows branch without changing pathlib's host platform.
    monkeypatch.setattr(storage, "os", SimpleNamespace(name="nt", open=os.open, SEEK_END=os.SEEK_END))
    monkeypatch.setitem(sys.modules, "msvcrt", SimpleNamespace(LK_NBLCK=1, LK_UNLCK=2, locking=locking))
    with pytest.raises(OSError, match="Windows lock busy"), storage.file_lock(tmp_path / "state"):
        pytest.fail("lock was not acquired")
    assert operations == [1]


def test_windows_lock_retries_contention_and_unlocks_once(tmp_path, monkeypatch):
    import errno
    from types import SimpleNamespace

    operations = []
    attempts = 0

    def locking(fd, mode, length):
        nonlocal attempts
        operations.append(mode)
        if mode == 1:
            attempts += 1
            if attempts == 1:
                raise OSError(errno.EACCES, "lock busy")

    monkeypatch.setattr(storage, "os", SimpleNamespace(name="nt", open=os.open, SEEK_END=os.SEEK_END))
    monkeypatch.setitem(
        sys.modules, "msvcrt",
        SimpleNamespace(LK_NBLCK=1, LK_UNLCK=2, locking=locking),
    )
    monkeypatch.setattr(storage.time, "sleep", lambda delay: None)

    with storage.file_lock(tmp_path / "state"):
        assert attempts == 2

    assert operations == [1, 1, 2]


def test_windows_lock_contention_times_out_without_unlock(tmp_path, monkeypatch):
    import errno
    from types import SimpleNamespace

    class FakeClock:
        now = 0.0

        def monotonic(self):
            return self.now

        def sleep(self, delay):
            self.now += delay

    clock = FakeClock()
    operations = []

    def locking(fd, mode, length):
        operations.append(mode)
        raise OSError(errno.EACCES, "lock busy")

    monkeypatch.setattr(storage, "os", SimpleNamespace(name="nt", open=os.open, SEEK_END=os.SEEK_END))
    monkeypatch.setitem(
        sys.modules, "msvcrt",
        SimpleNamespace(LK_NBLCK=1, LK_UNLCK=2, locking=locking),
    )
    monkeypatch.setattr(storage.time, "monotonic", clock.monotonic)
    monkeypatch.setattr(storage.time, "sleep", clock.sleep)

    with pytest.raises(TimeoutError, match="Timed out waiting for storage lock"):
        with storage.file_lock(tmp_path / "state"):
            pytest.fail("lock was not acquired")

    assert clock.now >= 30.0
    assert operations
    assert set(operations) == {1}
