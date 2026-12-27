"""Bounded pipe ingestion and cleanup of an owned POSIX process group."""

import os
import selectors
import signal
import subprocess
import time
from dataclasses import dataclass


@dataclass(frozen=True)
class RunResult:
    returncode: int
    stdout: bytes
    stderr: bytes
    fault: str | None = None


def _group_exists(pid):
    try:
        os.killpg(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except OSError:
        return True  # Absence could not be established.


def _kill_group(pid):
    try:
        os.killpg(pid, signal.SIGKILL)
        return True
    except ProcessLookupError:
        return True
    except OSError:
        return False


def _await_group_exit(process, timeout=2):
    deadline = time.monotonic() + timeout
    while True:
        process.poll()  # Reap the owned leader if it exited after wait's deadline.
        if not _group_exists(process.pid):
            return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.01)


def _finish(process, fault):
    if fault:
        _kill_group(process.pid)
    try:
        process.wait(timeout=2)
    except subprocess.TimeoutExpired:
        fault = fault or "CLI_TIMEOUT"
    if _group_exists(process.pid):
        _kill_group(process.pid)
        if not _await_group_exit(process):
            return "CLI_CLEANUP_UNCERTAIN"
        fault = fault or "CLI_DESCENDANTS_REMAINED"
    return fault


def run_bounded(argv, *, cwd, timeout=45, max_output=16 * 1024 * 1024, keep_fds=()):
    """Read at most limit+1 bytes per stream, then stop the owned process group.

    Only `keep_fds` descriptors are inherited; a lock among them outlives this process.
    A cleanup-uncertain outcome must never trigger automatic rollback by the caller.
    The selected upstream binary is trusted not to escape its process group/sandbox.
    """
    if timeout <= 0 or max_output < 1:
        raise ValueError("Invalid process limits")
    process = subprocess.Popen(
        argv,
        cwd=cwd,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        bufsize=0,
        start_new_session=True,
        pass_fds=keep_fds,
    )
    buffers = {"stdout": bytearray(), "stderr": bytearray()}
    selector = None
    fault = None
    deadline = time.monotonic() + timeout
    try:
        selector = selectors.DefaultSelector()
        for name, pipe in (("stdout", process.stdout), ("stderr", process.stderr)):
            os.set_blocking(pipe.fileno(), False)
            selector.register(pipe, selectors.EVENT_READ, name)
        while selector.get_map() or process.poll() is None:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                fault = "CLI_TIMEOUT"
                break
            if not selector.get_map():
                try:
                    process.wait(timeout=remaining)
                except subprocess.TimeoutExpired:
                    fault = "CLI_TIMEOUT"
                break
            for key, _ in selector.select(remaining):
                name = key.data
                data = os.read(
                    key.fileobj.fileno(), min(65536, max_output + 1 - len(buffers[name]))
                )
                if not data:
                    selector.unregister(key.fileobj)
                    key.fileobj.close()
                else:
                    buffers[name].extend(data)
                    if len(buffers[name]) > max_output:
                        fault = "CLI_OUTPUT_TOO_LARGE"
                        break
            if fault:
                break
    except (OSError, ValueError):
        fault = "CLI_IO_FAILED"
    except BaseException:
        # Interruptions are not successful outcomes; reap/stop the group before propagating.
        _finish(process, "CLI_INTERRUPTED")
        raise
    finally:
        if selector is not None:
            try:
                selector.close()
            except (OSError, ValueError):
                fault = fault or "CLI_IO_FAILED"
        for pipe in (process.stdout, process.stderr):
            if not pipe.closed:
                try:
                    pipe.close()
                except (OSError, ValueError):
                    fault = fault or "CLI_IO_FAILED"
    fault = _finish(process, fault)
    return RunResult(
        process.returncode if process.returncode is not None else -1,
        bytes(buffers["stdout"]),
        bytes(buffers["stderr"]),
        fault,
    )
