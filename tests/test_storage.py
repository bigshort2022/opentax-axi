import os
import stat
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
    write_json,
)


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
