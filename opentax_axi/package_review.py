"""Read-only fingerprints of explicitly selected draft files, never filing approval.

Manifest schema: ``package-manifest/1`` with exact keys ``schema``, ``context``,
``files`` and ``digest``. Each sorted file record has ``path``, ``size`` and
``sha256``. The digest is SHA-256 of ASCII canonical JSON (sorted keys, compact
separators, ensure_ascii=True) of the other three fields. Names and context
remain private even though file contents are not included.

A manifest is not authenticated: callers must retain a trusted original outside
this API. Exclude concurrent writers. Descriptor-relative no-follow reads and
metadata rechecks detect ordinary races, but do not provide an atomic snapshot
or certify later filesystem state. Filesystem read-access metadata may change.
"""

import errno
import hashlib
import json
import os
import re
import stat
from contextlib import contextmanager
from typing import NoReturn

from .contracts import PublicCodeError

MAX_FILES = 256
MAX_FILE_BYTES = 128 * 1024 * 1024
MAX_TOTAL_BYTES = 512 * 1024 * 1024
MAX_PATH_BYTES = 1024
CHUNK_BYTES = 65536
_SCHEMA = "package-manifest/1"
_HEX = re.compile(r"[0-9a-f]{64}\Z")


def _fail(code: str) -> NoReturn:
    raise PublicCodeError(code) from None


def _context(context):
    if (
        type(context) is not dict
        or len(context) != 3
        or set(context) != {"return_ref", "tax_year", "jurisdiction"}
    ):
        _fail("package_invalid_context")
    ref = context["return_ref"]
    year = context["tax_year"]
    jurisdiction = context["jurisdiction"]
    if (
        type(ref) is not str
        or not 1 <= len(ref) <= 128
        or ref != ref.strip()
        or not ref.isprintable()
        or type(year) is not int
        or year not in range(2022, 2026)
        or type(jurisdiction) is not str
        or jurisdiction not in ("federal", "CA")
    ):
        _fail("package_invalid_context")
    return dict(context)


def _path(name):
    if type(name) is not str or not 1 <= len(name) <= MAX_PATH_BYTES:
        _fail("package_invalid_path")
    try:
        encoded = name.encode("utf-8")
    except UnicodeError:
        _fail("package_invalid_path")
    parts = name.split("/")
    if (
        not 1 <= len(encoded) <= MAX_PATH_BYTES
        or "\\" in name
        or not name.isprintable()
        or any(part in ("", ".", "..") or len(part.encode("utf-8")) > 255 for part in parts)
    ):
        _fail("package_invalid_path")
    return name


def _files(files):
    if type(files) is not list or not files:
        _fail("package_invalid_files")
    if len(files) > MAX_FILES:
        _fail("package_limit_exceeded")
    names = [_path(name) for name in files]
    if len(set(names)) != len(names):
        _fail("package_invalid_files")
    return sorted(names)


def _root_path(root):
    try:
        name = os.fspath(root)
    except TypeError:
        _fail("package_invalid_path")
    if type(name) is not str or not 1 <= len(name) <= 4096 or "\x00" in name:
        _fail("package_invalid_path")
    if ".." in name.split("/"):
        _fail("package_invalid_path")
    try:
        name.encode("utf-8")
        return os.path.abspath(name)
    except (OSError, UnicodeError):
        _fail("package_invalid_path")


@contextmanager
def _directory(base, parts):
    """Walk from an already opened directory without following any symlinks."""
    fd = os.dup(base)
    try:
        for part in parts:
            next_fd = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = next_fd
        yield fd
    finally:
        os.close(fd)


@contextmanager
def _root(name):
    fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        with _directory(fd, [part for part in name.split("/") if part]) as root_fd:
            yield root_fd
    finally:
        os.close(fd)


def _identity(info):
    return (info.st_dev, info.st_ino)


def _snapshot(info):
    return (
        info.st_dev,
        info.st_ino,
        info.st_mode,
        info.st_nlink,
        info.st_size,
        info.st_mtime_ns,
        info.st_ctime_ns,
    )


def _regular(info):
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        _fail("package_unsafe_path")
    if info.st_size > MAX_FILE_BYTES:
        _fail("package_limit_exceeded")


def _hash_file(root_fd, name, remaining):
    parts = name.split("/")
    with _directory(root_fd, parts[:-1]) as parent:
        before = os.stat(parts[-1], dir_fd=parent, follow_symlinks=False)
        _regular(before)
        if before.st_size > remaining:
            _fail("package_limit_exceeded")
        fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
        try:
            opened = os.fstat(fd)
            _regular(opened)
            if _snapshot(before) != _snapshot(opened):
                _fail("package_changed")
            digest = hashlib.sha256()
            size = 0
            while chunk := os.read(fd, CHUNK_BYTES):
                size += len(chunk)
                if size > MAX_FILE_BYTES or size > remaining:
                    _fail("package_limit_exceeded")
                digest.update(chunk)
            after = os.fstat(fd)
            if size != before.st_size or _snapshot(after) != _snapshot(before):
                _fail("package_changed")
        finally:
            os.close(fd)
    return {"path": name, "size": size, "sha256": digest.hexdigest()}, _snapshot(after)


def _capture(root, names, context):
    records = []
    snapshots = []
    total = 0
    identities = set()
    with _root(root) as root_fd:
        identity = _identity(os.fstat(root_fd))
        for name in names:
            record, snapshot = _hash_file(root_fd, name, MAX_TOTAL_BYTES - total)
            if snapshot[:2] in identities:
                _fail("package_invalid_files")
            identities.add(snapshot[:2])
            records.append(record)
            snapshots.append(snapshot)
            total += record["size"]
        # Reopen the caller's root and each parent to catch replaced path bindings.
        with _root(root) as current:
            if _identity(os.fstat(current)) != identity:
                _fail("package_changed")
            for name, snapshot in zip(names, snapshots):
                parts = name.split("/")
                with _directory(current, parts[:-1]) as parent:
                    info = os.stat(parts[-1], dir_fd=parent, follow_symlinks=False)
                    _regular(info)
                    if _snapshot(info) != snapshot:
                        _fail("package_changed")
    manifest = {"schema": _SCHEMA, "context": context, "files": records}
    canonical = json.dumps(manifest, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    manifest["digest"] = hashlib.sha256(canonical.encode("ascii")).hexdigest()
    return manifest


def _io_failure(error):
    if error.errno in (errno.ELOOP, errno.ENOTDIR):
        _fail("package_unsafe_path")
    _fail("package_io_error")


def capture(root, files, context):
    """Hash an explicit nonempty list of relative file-name strings under root.

    Context has exactly return_ref (printable nonblank string, at most 128
    characters), tax_year (exact int 2022–2025), jurisdiction (federal or CA).
    Root accepts str/PathLike, but no symlink component, including ancestors.
    Files accept canonical POSIX relative strings only, never glob expansion.
    Errors are fixed-code ValueError; no file content/path/error is echoed.
    """
    context = _context(context)
    names = _files(files)
    root = _root_path(root)
    try:
        return _capture(root, names, context)
    except OSError as error:
        _io_failure(error)


def _manifest(manifest):
    if (
        type(manifest) is not dict
        or len(manifest) != 4
        or set(manifest) != {"schema", "context", "files", "digest"}
        or type(manifest["schema"]) is not str
        or manifest["schema"] != _SCHEMA
        or type(manifest["digest"]) is not str
        or not _HEX.fullmatch(manifest["digest"])
    ):
        _fail("package_invalid_manifest")
    try:
        _context(manifest["context"])
    except ValueError:
        _fail("package_invalid_manifest")
    files = manifest["files"]
    if type(files) is not list or not files:
        _fail("package_invalid_manifest")
    if len(files) > MAX_FILES:
        _fail("package_limit_exceeded")
    names = []
    total = 0
    for record in files:
        if (
            type(record) is not dict
            or len(record) != 3
            or set(record) != {"path", "size", "sha256"}
            or type(record["size"]) is not int
            or record["size"] < 0
            or type(record["sha256"]) is not str
            or not _HEX.fullmatch(record["sha256"])
        ):
            _fail("package_invalid_manifest")
        try:
            names.append(_path(record["path"]))
        except ValueError:
            _fail("package_invalid_manifest")
        total += record["size"]
        if record["size"] > MAX_FILE_BYTES or total > MAX_TOTAL_BYTES:
            _fail("package_limit_exceeded")
    if len(set(names)) != len(names):
        _fail("package_invalid_manifest")
    return sorted(names)


def verify(root, manifest, context):
    """Reconstruct the entire manifest from fresh reads; return True or fixed error.

    A mismatch is never an approval. A trusted original manifest and caller-
    selected context are essential: hashes alone do not authenticate a package.
    Unselected files are neither read nor certified.
    """
    context = _context(context)
    names = _manifest(manifest)
    if manifest["context"] != context:
        _fail("package_context_mismatch")
    root = _root_path(root)
    try:
        reconstructed = _capture(root, names, context)
    except OSError as error:
        _io_failure(error)
    if reconstructed != manifest:
        _fail("package_changed")
    return True
