"""Small Linux-only boundary. There is intentionally no run(argv) public API."""

import os
import selectors
import subprocess
import sys
import time
from threading import Thread

from .policy import COMMANDS, FILES
from .schema import Status

MAX_BYTES = 256 * 1024
TIMEOUT = 2.0
REAP_TIMEOUT = 0.5


class ReadFailure(Exception):
    def __init__(self, status: Status, note: str = ""):
        self.status = status
        self.note = note
        super().__init__(status.value)


def native_allowed() -> bool:
    return sys.platform.startswith("linux") and os.geteuid() != 0


def _executable(key: str) -> tuple[str, ...]:
    argv = COMMANDS[key]
    for path in (argv[0], argv[0].removeprefix("/usr")):
        if os.path.isfile(path) and os.access(path, os.X_OK):
            return (path, *argv[1:])
    raise ReadFailure(Status.MISSING)


def present(key: str) -> bool:
    if key in FILES:
        return os.path.isfile(FILES[key])
    try:
        _executable(key)
        return True
    except ReadFailure:
        return False


def _bounded_pipe(proc: subprocess.Popen) -> bytes:
    deadline = time.monotonic() + TIMEOUT
    buf = bytearray()
    with selectors.DefaultSelector() as poll:
        poll.register(proc.stdout, selectors.EVENT_READ)
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0 or not poll.select(remaining):
                raise ReadFailure(Status.TIMEOUT)
            part = os.read(proc.stdout.fileno(), min(8192, MAX_BYTES + 1 - len(buf)))
            if not part:
                break
            buf.extend(part)
            if len(buf) > MAX_BYTES:
                raise ReadFailure(Status.PARTIAL, "Output exceeded the safety limit.")
    # EOF need not mean the child has exited. Share the original deadline.
    try:
        proc.wait(timeout=max(0, deadline - time.monotonic()))
    except subprocess.TimeoutExpired:
        raise ReadFailure(Status.TIMEOUT) from None
    return bytes(buf)


def _cleanup(proc: subprocess.Popen) -> None:
    """Reap a failed read without Popen.__exit__'s unbounded wait."""
    proc.stdout.close()
    if proc.poll() is not None:
        return
    try:
        proc.kill()
    except ProcessLookupError:
        pass  # Child exited between poll and kill. Still collect its status.
    try:
        proc.wait(timeout=REAP_TIMEOUT)
    except subprocess.TimeoutExpired:
        # SIGKILL can be delayed by a kernel read. Keep a reaper alive without
        # blocking the session or overwriting the original failure status.
        Thread(target=proc.wait, daemon=True, name="silica-reap").start()


def _command(key: str) -> bytes:
    proc = subprocess.Popen(
        _executable(key),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        shell=False,
        cwd="/",
        close_fds=True,
        env={"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LC_ALL": "C"},
    )
    try:
        result = _bounded_pipe(proc)
    finally:
        _cleanup(proc)
    if proc.returncode or key == "dmidecode":
        if (
            b"permission denied" in result.lower()
            or b"operation not permitted" in result.lower()
        ):
            raise ReadFailure(Status.DENIED, "No privilege escalation was attempted.")
        if proc.returncode:
            raise ReadFailure(Status.UNKNOWN, "The utility could not read this system.")
    return result


def read(key: str) -> str:
    if type(key) is not str or (key not in FILES and key not in COMMANDS):
        raise ValueError("Source outside policy")
    if not native_allowed():
        raise ReadFailure(Status.UNSUPPORTED, "Use a non-root Linux account.")
    try:
        if key in COMMANDS:
            data = _command(key)
        else:
            with open(FILES[key], "rb") as handle:
                data = handle.read(MAX_BYTES + 1)
            if len(data) > MAX_BYTES:
                raise ReadFailure(Status.PARTIAL, "Output exceeded the safety limit.")
        return data.decode("utf-8", "replace").strip()
    except FileNotFoundError:
        raise ReadFailure(Status.MISSING) from None
    except PermissionError:
        raise ReadFailure(Status.DENIED) from None
    except OSError:
        raise ReadFailure(Status.UNKNOWN) from None
