"""Restrictive artifact I/O and cooperative process exclusion."""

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


def regular_bytes(path, private=False, limit=MAX_JSON_BYTES):
    path = Path(path).absolute()
    if path != path.resolve():
        raise GuardError("SYMLINK_PATH")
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
    path = Path(path).absolute()
    if path != path.resolve():
        raise GuardError("SYMLINK_PATH")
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
    directory = Path(workspace) / ".state"
    if directory != directory.resolve(strict=True):
        raise GuardError("SYMLINK_STATE")
    path = directory / ".opentax-axi.lock"
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    except FileExistsError as exc:
        raise GuardError("WORKSPACE_BUSY") from exc
    mine = os.fstat(fd)
    try:
        os.write(fd, str(os.getpid()).encode())
        yield
    finally:
        try:
            current = path.lstat()
            if (current.st_dev, current.st_ino) == (mine.st_dev, mine.st_ino):
                path.unlink()
        except FileNotFoundError:
            pass
        os.close(fd)
