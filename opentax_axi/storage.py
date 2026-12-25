"""Restrictive artifact I/O and cooperative process exclusion."""

import fcntl
import os
import stat
import uuid
from contextlib import contextmanager
from pathlib import Path

from .contracts import MAX_JSON_BYTES, GuardError, canonical, identifier


def reject_code_location(path, error_code):
    code_root = Path(__file__).resolve().parents[1]
    location = Path(path).resolve()
    if location == code_root or code_root in location.parents:
        raise GuardError(error_code)


def trusted_path(path):
    """Canonical absolute path that follows only root-installed symlink components.

    macOS reaches /tmp, /var and /etc through root-owned links in a root-owned
    directory; those resolve. A link anyone else could have planted is refused.
    """
    path = Path(path).absolute()
    current = Path(path.anchor)
    pending = list(reversed(path.parts[1:]))
    hops = 0
    while pending:
        part = pending.pop()
        if part == "..":
            current = current.parent
            continue
        step = current / part
        try:
            info = step.lstat()
        except FileNotFoundError:
            current = step  # Not yet created, so not a link.
            continue
        if not stat.S_ISLNK(info.st_mode):
            current = step
            continue
        hops += 1
        holder = current.stat()
        # A root-owned link can be hard-linked into a writable directory; require both.
        if info.st_uid != 0 or holder.st_uid != 0 or holder.st_mode & 0o022 or hops > 32:
            raise GuardError("SYMLINK_PATH")
        target = Path(os.readlink(step))
        if target.is_absolute():
            current = Path(target.anchor)
            pending.extend(reversed(target.parts[1:]))
        else:
            pending.extend(reversed(target.parts))
    return current


def regular_bytes(path, private=False, limit=MAX_JSON_BYTES):
    path = trusted_path(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != os.getuid():
            raise GuardError("UNSAFE_FILE")
        if private and info.st_mode & 0o077:
            raise GuardError("NONPRIVATE_FILE")
        if info.st_size > limit:
            raise GuardError("INPUT_TOO_LARGE")
        with os.fdopen(fd, "rb", closefd=False) as file:
            data = file.read(limit + 1)
        if len(data) > limit:
            raise GuardError("INPUT_TOO_LARGE")
        return data
    finally:
        os.close(fd)


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def private_directory(path, create=False):
    path = trusted_path(path)
    if create:
        path.mkdir(mode=0o700, parents=True, exist_ok=False)
        sync_directory(path.parent)
    info = path.stat()
    if not stat.S_ISDIR(info.st_mode) or info.st_mode & 0o077 or info.st_uid != os.getuid():
        raise GuardError("NONPRIVATE_DIRECTORY")
    return path


def write_exclusive(path, data):
    path = Path(path)
    private_directory(path.parent)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(fd, "wb", closefd=False) as file:
            file.write(data)
            file.flush()
            os.fsync(fd)
        sync_directory(path.parent)
    finally:
        os.close(fd)


def write_json(path, value):
    write_exclusive(path, (canonical(value) + "\n").encode())


def replace_json(path, value):
    path = Path(path)
    temporary = path.parent / (".receipt-" + uuid.uuid4().hex)
    write_json(temporary, value)
    try:
        os.replace(temporary, path)
        sync_directory(path.parent)
    finally:
        temporary.unlink(missing_ok=True)


def state_path(workspace, return_id):
    workspace = Path(workspace).resolve(strict=True)
    if not workspace.is_dir():
        raise GuardError("INVALID_WORKSPACE")
    path = workspace / ".state" / "returns" / identifier(return_id, True) / "return.json"
    if path != path.resolve(strict=True):
        raise GuardError("SYMLINK_STATE")
    return path


def binary_identity(binary):
    binary = Path(binary).resolve(strict=True)
    if not binary.is_file() or not os.access(binary, os.X_OK):
        raise GuardError("INVALID_EXECUTABLE")
    # Executables are large; stream the fingerprint rather than holding a binary in RAM.
    import hashlib

    digest = hashlib.sha256()
    with binary.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)
    return str(binary), digest.hexdigest()


@contextmanager
def workspace_lock(workspace):
    """Hold the cooperative writer lock; yields the descriptor an upstream writer inherits.

    The kernel releases it when the last holder exits: a killed guard leaves no stale
    lock, and a surviving writer keeps the workspace busy. The file is never removed,
    because unlinking it would let a new guard lock a different file than a survivor.
    """
    directory = Path(workspace) / ".state"
    if directory != directory.resolve(strict=True):
        raise GuardError("SYMLINK_STATE")
    fd = os.open(directory / ".opentax-axi.lock", os.O_RDONLY | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != os.getuid():
            raise GuardError("UNSAFE_FILE")
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise GuardError("WORKSPACE_BUSY") from exc
        # Earlier guard versions recorded a PID and relied on the file's existence.
        if info.st_size:
            raise GuardError("STALE_LOCK_REQUIRES_RECOVERY")
        yield fd
    finally:
        os.close(fd)
