import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from opentax_axi.contracts import GuardError
from opentax_axi.storage import (
    binary_identity,
    private_directory,
    regular_bytes,
    replace_json,
    workspace_lock,
    write_json,
)

CHECKOUT = Path(__file__).resolve().parents[1]
HOLD_LOCK = """
import sys, time
from opentax_axi.storage import workspace_lock
with workspace_lock(sys.argv[1]):
    print("held", flush=True)
    time.sleep(60)
"""


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve()

    def tearDown(self):
        self.temp.cleanup()

    def test_hardlinked_inputs_are_refused(self):
        source = self.root / "source.json"
        write_json(source, {"field": "retained"})
        linked = self.root / "linked.json"
        os.link(source, linked)
        with self.assertRaises(GuardError):
            regular_bytes(linked, private=True)

    def test_oversized_inputs_are_refused_before_read(self):
        source = self.root / "large.json"
        write_json(source, {"field": "larger-than-test-limit"})
        with self.assertRaises(GuardError):
            regular_bytes(source, limit=4)

    def test_nonprivate_artifact_directory_is_refused(self):
        directory = self.root / "shared"
        directory.mkdir(mode=0o755)
        directory.chmod(0o755)
        with self.assertRaises(GuardError):
            private_directory(directory)

    def test_user_symlinked_directory_is_refused(self):
        real = self.root / "real"
        real.mkdir(mode=0o700)
        write_json(real / "record.json", {"field": "retained"})
        link = self.root / "link"
        link.symlink_to(real, target_is_directory=True)
        for call in (
            lambda: regular_bytes(link / "record.json", private=True),
            lambda: private_directory(link),
        ):
            with self.assertRaises(GuardError) as ctx:
                call()
            self.assertEqual(ctx.exception.code, "SYMLINK_PATH")

    def test_parent_reference_without_symlink_is_accepted(self):
        (self.root / "sub").mkdir(mode=0o700)
        write_json(self.root / "record.json", {"field": "retained"})
        self.assertEqual(
            regular_bytes(self.root / "sub" / ".." / "record.json", private=True),
            b'{"field":"retained"}\n',
        )

    @unittest.skipUnless(
        Path("/tmp").is_symlink() and Path("/tmp").lstat().st_uid == 0,
        "no root-installed /tmp alias on this platform",
    )
    def test_root_installed_tmp_alias_is_accepted(self):
        directory = Path(tempfile.mkdtemp(dir="/tmp"))
        self.addCleanup(shutil.rmtree, directory)
        record = directory / "record.json"
        record.write_bytes(b"{}")
        record.chmod(0o600)
        self.assertEqual(regular_bytes(record, private=True), b"{}")
        self.assertEqual(private_directory(directory), directory.resolve())

    def workspace(self):
        work = self.root / "workspace"
        (work / ".state").mkdir(parents=True, mode=0o700)
        return work

    def assert_lock_refused(self, work, code="WORKSPACE_BUSY"):
        with self.assertRaises(GuardError) as ctx:
            with workspace_lock(work):
                pass
        self.assertEqual(ctx.exception.code, code)

    def test_second_holder_is_refused_until_the_first_releases(self):
        work = self.workspace()
        with workspace_lock(work):
            self.assert_lock_refused(work)
        with workspace_lock(work):
            pass

    def test_lock_of_a_killed_process_is_not_stale(self):
        work = self.workspace()
        with subprocess.Popen(
            [sys.executable, "-c", HOLD_LOCK, str(work)], stdout=subprocess.PIPE, cwd=CHECKOUT
        ) as holder:
            self.assertEqual(holder.stdout.readline(), b"held\n")
            self.assert_lock_refused(work)
            holder.kill()
            holder.wait()
            with workspace_lock(work):
                pass

    def test_surviving_writer_that_inherited_the_lock_keeps_workspace_busy(self):
        work = self.workspace()
        with workspace_lock(work) as lock:
            writer = subprocess.Popen(
                [sys.executable, "-c", "import sys; sys.stdin.read()"],
                stdin=subprocess.PIPE,
                pass_fds=(lock,),
            )
        with writer:
            self.assert_lock_refused(work)
        with workspace_lock(work):
            pass

    def test_nonempty_lock_of_an_earlier_guard_requires_recovery(self):
        work = self.workspace()
        lock = work / ".state/.opentax-axi.lock"
        lock.write_text("12345")
        lock.chmod(0o600)
        self.assert_lock_refused(work, "STALE_LOCK_REQUIRES_RECOVERY")
        self.assertEqual(lock.read_text(), "12345")

    def test_nonexecutable_tool_is_refused(self):
        executable = self.root / "not-executable"
        executable.write_text("not a tool")
        executable.chmod(0o600)
        with self.assertRaises(GuardError):
            binary_identity(executable)

    def capture_fsync(self):
        seen = []
        real = os.fsync

        def sync(fd):
            seen.append(stat.S_ISDIR(os.fstat(fd).st_mode))
            real(fd)

        return seen, sync

    def test_reservation_file_and_directory_are_synced(self):
        seen, sync = self.capture_fsync()
        with patch("opentax_axi.storage.os.fsync", sync):
            write_json(self.root / "record.json", {"status": "in_progress"})
        self.assertIn(False, seen)
        self.assertIn(True, seen)

    def test_atomic_replacement_syncs_rename_directory(self):
        write_json(self.root / "record.json", {"status": "in_progress"})
        seen, sync = self.capture_fsync()
        with patch("opentax_axi.storage.os.fsync", sync):
            replace_json(self.root / "record.json", {"status": "verified"})
        self.assertGreaterEqual(seen.count(True), 2)

    def test_new_ledger_directory_creation_is_synced(self):
        seen, sync = self.capture_fsync()
        with patch("opentax_axi.storage.os.fsync", sync):
            private_directory(self.root / "ledger", create=True)
        self.assertIn(True, seen)


if __name__ == "__main__":
    unittest.main()
