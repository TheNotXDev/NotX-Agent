"""Start Windows children suspended and contain their descendants before release."""
from __future__ import annotations

from contextlib import contextmanager
import ctypes as c
from ctypes import wintypes as w
import subprocess


class _BasicLimits(c.Structure):
    _fields_ = [("ProcessTime", c.c_int64), ("JobTime", c.c_int64), ("Flags", w.DWORD),
                ("MinWorkingSet", c.c_size_t), ("MaxWorkingSet", c.c_size_t),
                ("ActiveProcesses", w.DWORD), ("Affinity", c.c_size_t),
                ("Priority", w.DWORD), ("Scheduling", w.DWORD)]


class _ExtendedLimits(c.Structure):
    _fields_ = [("Basic", _BasicLimits), ("IoCounters", c.c_uint64 * 6),
                ("MemoryLimitsAndPeaks", c.c_size_t * 4)]


class _ThreadEntry(c.Structure):
    _fields_ = [("size", w.DWORD), ("usage", w.DWORD), ("tid", w.DWORD),
                ("pid", w.DWORD), ("priority", w.LONG), ("delta", w.LONG), ("flags", w.DWORD)]


def _api(name, result, *args):
    fn = getattr(_kernel, name)
    fn.argtypes, fn.restype = args, result
    return fn


_kernel = c.WinDLL("kernel32", use_last_error=True)
_job = _api("CreateJobObjectW", w.HANDLE, w.LPVOID, w.LPCWSTR)
_configure = _api("SetInformationJobObject", w.BOOL, w.HANDLE, c.c_int, w.LPVOID, w.DWORD)
_assign = _api("AssignProcessToJobObject", w.BOOL, w.HANDLE, w.HANDLE)
_terminate = _api("TerminateJobObject", w.BOOL, w.HANDLE, w.UINT)
_open_process = _api("OpenProcess", w.HANDLE, w.DWORD, w.BOOL, w.DWORD)
_snapshot = _api("CreateToolhelp32Snapshot", w.HANDLE, w.DWORD, w.DWORD)
_first = _api("Thread32First", w.BOOL, w.HANDLE, c.POINTER(_ThreadEntry))
_next = _api("Thread32Next", w.BOOL, w.HANDLE, c.POINTER(_ThreadEntry))
_open_thread = _api("OpenThread", w.HANDLE, w.DWORD, w.BOOL, w.DWORD)
_resume = _api("ResumeThread", w.DWORD, w.HANDLE)
_close = _api("CloseHandle", w.BOOL, w.HANDLE)


@contextmanager
def _handle(value):
    if not value or value == w.HANDLE(-1).value:
        raise c.WinError(c.get_last_error())
    try:
        yield value
    finally:
        _close(value)


def _release_primary(pid):
    # Popen closes the primary thread handle. The new process has never run
    # user code, so its primary thread is the only one we expect to resume.
    with _handle(_snapshot(4, 0)) as snapshot:  # TH32CS_SNAPTHREAD
        entry = _ThreadEntry()
        entry.size = c.sizeof(entry)
        found = _first(snapshot, c.byref(entry))
        while found:
            if entry.pid == pid:
                with _handle(_open_thread(2, False, entry.tid)) as thread:
                    if _resume(thread) != 1:
                        raise RuntimeError("Could not release the supervised process thread.")
                    return
            entry.size = c.sizeof(entry)
            found = _next(snapshot, c.byref(entry))
    raise RuntimeError("Could not locate the supervised process thread.")


@contextmanager
def contained_child(command, options):
    with _handle(_job(None, None)) as job:
        limits = _ExtendedLimits()
        limits.Basic.Flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not _configure(job, 9, c.byref(limits), c.sizeof(limits)):
            raise c.WinError(c.get_last_error())
        options = dict(options)
        options["creationflags"] = options.get("creationflags", 0) | 4  # CREATE_SUSPENDED
        with subprocess.Popen(command, **options) as process:
            try:
                with _handle(_open_process(0x101, False, process.pid)) as child:
                    if not _assign(job, child):
                        raise c.WinError(c.get_last_error())
                def terminate_job():
                    if not _terminate(job, 1):
                        raise c.WinError(c.get_last_error())
                    process.wait()
                process.terminate_job = terminate_job
                _release_primary(process.pid)
                yield process
            finally:
                # Also reap a suspended child if job assignment failed.
                if process.poll() is None:
                    process.kill()
                    process.wait()
