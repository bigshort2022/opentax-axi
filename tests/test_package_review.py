"""Generic, taxpayer-free package manifest tests."""

import copy
import hashlib
import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


class PackageReviewTests(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.find_spec("opentax_axi.package_review")
        self.assertIsNotNone(spec, "read-only package review API is not implemented")
        from opentax_axi import package_review

        self.api = package_review
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        (self.root / "forms").mkdir()
        (self.root / "forms" / "draft.txt").write_bytes(b"generic draft\n")
        (self.root / "notes.txt").write_bytes(b"generic notes\n")
        self.context = {"return_ref": "generic-return", "tax_year": 2023, "jurisdiction": "CA"}
        self.files = ["forms/draft.txt", "notes.txt"]

    def assertCode(self, code, function, *args):
        with self.assertRaises(ValueError) as raised:
            function(*args)
        self.assertEqual(str(raised.exception), code)
        self.assertIsNone(raised.exception.__cause__)
        self.assertTrue(raised.exception.__suppress_context__)

    def test_capture_verify_deterministic_and_read_only(self):
        before = {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*.txt")}
        original_context = copy.deepcopy(self.context)
        manifest = self.api.capture(self.root, self.files, self.context)
        self.assertEqual(manifest["schema"], "package-manifest/1")
        self.assertEqual(manifest["context"], self.context)
        self.assertEqual([f["path"] for f in manifest["files"]], sorted(self.files))
        self.assertEqual(manifest["files"][0]["size"], len(b"generic draft\n"))
        self.assertEqual(
            manifest["files"][0]["sha256"], hashlib.sha256(b"generic draft\n").hexdigest()
        )
        self.assertEqual(manifest, self.api.capture(self.root, self.files[::-1], self.context))
        self.assertTrue(self.api.verify(self.root, json.loads(json.dumps(manifest)), self.context))
        self.assertEqual(self.context, original_context)
        self.assertEqual(self.files, ["forms/draft.txt", "notes.txt"])
        self.assertEqual(
            before, {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*.txt")}
        )
        self.assertEqual(len(list(self.root.rglob("*"))), 3)
        manifest["context"]["return_ref"] = "separate-copy"
        self.assertEqual(self.context, original_context)

    def test_digest_binds_context_names_sizes_and_content(self):
        baseline = self.api.capture(self.root, self.files, self.context)
        for key, value in (
            ("return_ref", "another"),
            ("tax_year", 2024),
            ("jurisdiction", "federal"),
        ):
            with self.subTest(key=key):
                context = dict(self.context, **{key: value})
                self.assertNotEqual(
                    baseline["digest"], self.api.capture(self.root, self.files, context)["digest"]
                )
        (self.root / "renamed.txt").write_bytes(b"generic notes\n")
        self.assertNotEqual(
            baseline["digest"],
            self.api.capture(self.root, [self.files[0], "renamed.txt"], self.context)["digest"],
        )
        (self.root / "notes.txt").write_bytes(b"generic NOTE!\n")
        self.assertNotEqual(
            baseline["digest"], self.api.capture(self.root, self.files, self.context)["digest"]
        )

    def test_context_exact_keys_and_strict_scalars(self):
        contexts = [None, [], {}, dict(self.context, extra=1)]
        for key, values in {
            "return_ref": [None, True, 1, [], {}, "", " ", " x", "x\n", "x" * 129],
            "tax_year": [True, False, 2021, 2026, 2023.0, "2023", None, []],
            "jurisdiction": [True, None, [], "ca", "California", "Federal", ""],
        }.items():
            contexts.extend(dict(self.context, **{key: value}) for value in values)
        for context in contexts:
            with self.subTest(context=context):
                self.assertCode(
                    "package_invalid_context", self.api.capture, self.root, self.files, context
                )
        for year in range(2022, 2026):
            for jurisdiction in ("federal", "CA"):
                self.api.capture(
                    self.root,
                    self.files,
                    dict(self.context, tax_year=year, jurisdiction=jurisdiction),
                )

    def test_rejects_invalid_file_lists_and_paths(self):
        for files in (None, "notes.txt", [], {}, ["notes.txt", "notes.txt"]):
            with self.subTest(files=files):
                self.assertCode(
                    "package_invalid_files", self.api.capture, self.root, files, self.context
                )
        for name in (
            "../notes.txt",
            "/notes.txt",
            "forms/../notes.txt",
            "./notes.txt",
            "forms//draft.txt",
            "forms/",
            "",
            "x\x00",
            "x\\y",
            7,
            None,
        ):
            with self.subTest(name=name):
                self.assertCode(
                    "package_invalid_path", self.api.capture, self.root, [name], self.context
                )

    def test_rejects_symlinks_in_file_parent_root_and_root_ancestor(self):
        (self.root / "linked.txt").symlink_to(self.root / "notes.txt")
        (self.root / "linked-dir").symlink_to(self.root / "forms", target_is_directory=True)
        for name in ("linked.txt", "linked-dir/draft.txt"):
            self.assertCode(
                "package_unsafe_path", self.api.capture, self.root, [name], self.context
            )
        with tempfile.TemporaryDirectory() as other:
            link = Path(other).resolve() / "alias"
            link.symlink_to(self.root, target_is_directory=True)
            for root, files in ((link, self.files), (link / "forms", ["draft.txt"])):
                self.assertCode("package_unsafe_path", self.api.capture, root, files, self.context)

    def test_rejects_hardlinks_directories_and_fifo_without_blocking(self):
        os.link(self.root / "notes.txt", self.root / "hard.txt")
        for name in ("hard.txt", "notes.txt", "forms"):
            self.assertCode(
                "package_unsafe_path", self.api.capture, self.root, [name], self.context
            )
        os.mkfifo(self.root / "pipe")
        self.assertCode("package_unsafe_path", self.api.capture, self.root, ["pipe"], self.context)

    def test_missing_paths_have_fixed_private_errors(self):
        self.assertCode(
            "package_io_error", self.api.capture, self.root, ["absent-secret.txt"], self.context
        )
        self.assertCode(
            "package_io_error",
            self.api.capture,
            self.root / "absent-root",
            self.files,
            self.context,
        )
        self.assertCode(
            "package_unsafe_path",
            self.api.capture,
            self.root / "notes.txt",
            self.files,
            self.context,
        )

    def test_verify_rejects_changed_missing_and_context(self):
        manifest = self.api.capture(self.root, self.files, self.context)
        self.assertCode(
            "package_context_mismatch",
            self.api.verify,
            self.root,
            manifest,
            dict(self.context, tax_year=2024),
        )
        (self.root / "notes.txt").write_bytes(b"generic NOTE!\n")
        self.assertCode("package_changed", self.api.verify, self.root, manifest, self.context)
        (self.root / "notes.txt").unlink()
        self.assertCode("package_io_error", self.api.verify, self.root, manifest, self.context)

    def test_verify_reconstructs_digest_and_rejects_tampering(self):
        baseline = self.api.capture(self.root, self.files, self.context)
        for change in ("digest", "sha256", "size", "path"):
            manifest = copy.deepcopy(baseline)
            if change == "digest":
                manifest["digest"] = "0" * 64
            elif change == "path":
                manifest["files"][0]["path"] = "notes.txt"
                manifest["files"][1]["path"] = "forms/draft.txt"
            else:
                manifest["files"][0][change] = "0" * 64 if change == "sha256" else 1
            with self.subTest(change=change):
                self.assertCode(
                    "package_changed", self.api.verify, self.root, manifest, self.context
                )
        manifest = copy.deepcopy(baseline)
        manifest["digest"] = "0" * 64
        manifest["files"][0]["sha256"] = "0" * 64
        self.assertCode("package_changed", self.api.verify, self.root, manifest, self.context)

    def test_verify_validates_manifest_before_filesystem_access(self):
        baseline = self.api.capture(self.root, self.files, self.context)
        invalid = [
            None,
            [],
            {},
            dict(baseline, extra=True),
            dict(baseline, schema="other"),
            dict(baseline, digest=True),
            dict(baseline, files=[]),
        ]
        for field, values in {
            "path": [None, "../secret", "/secret"],
            "size": [True, -1, 1.0],
            "sha256": [True, "x", "A" * 64],
        }.items():
            for value in values:
                manifest = copy.deepcopy(baseline)
                manifest["files"][0][field] = value
                invalid.append(manifest)
        manifest = copy.deepcopy(baseline)
        manifest["files"].append(copy.deepcopy(manifest["files"][0]))
        invalid.append(manifest)
        manifest = copy.deepcopy(baseline)
        manifest["files"][0]["extra"] = "untrusted"
        invalid.append(manifest)
        for manifest in invalid:
            with self.subTest(manifest=manifest):
                self.assertCode(
                    "package_invalid_manifest",
                    self.api.verify,
                    self.root / "missing",
                    manifest,
                    self.context,
                )

    def test_bounded_counts_paths_and_bytes(self):
        with patch.object(self.api, "MAX_FILES", 1):
            self.assertCode(
                "package_limit_exceeded", self.api.capture, self.root, self.files, self.context
            )
        with patch.object(self.api, "MAX_FILE_BYTES", 2):
            self.assertCode(
                "package_limit_exceeded", self.api.capture, self.root, self.files, self.context
            )
        with patch.object(self.api, "MAX_TOTAL_BYTES", 20):
            self.assertCode(
                "package_limit_exceeded", self.api.capture, self.root, self.files, self.context
            )
        self.assertCode(
            "package_invalid_path", self.api.capture, self.root, ["a" * 1025], self.context
        )
        manifest = self.api.capture(self.root, self.files, self.context)
        with patch.object(self.api, "MAX_TOTAL_BYTES", 20):
            self.assertCode(
                "package_limit_exceeded", self.api.verify, self.root, manifest, self.context
            )

    def test_rejects_case_aliases_of_same_file_on_case_insensitive_filesystems(self):
        alias = self.root / "NOTES.TXT"
        if alias.exists():
            self.assertCode(
                "package_invalid_files",
                self.api.capture,
                self.root,
                ["notes.txt", "NOTES.TXT"],
                self.context,
            )
        else:
            alias.write_bytes(b"distinct file\n")
            self.assertEqual(
                len(self.api.capture(self.root, ["notes.txt", "NOTES.TXT"], self.context)["files"]),
                2,
            )

    def test_detects_mutation_during_hashing(self):
        real_read = os.read
        changed = False

        def changing_read(fd, size):
            nonlocal changed
            data = real_read(fd, size)
            if data and not changed:
                changed = True
                with (self.root / "notes.txt").open("ab") as stream:
                    stream.write(b"changed")
            return data

        with patch.object(self.api.os, "read", side_effect=changing_read):
            self.assertCode(
                "package_changed", self.api.capture, self.root, ["notes.txt"], self.context
            )

    def test_rechecks_earlier_files_after_later_file_reads(self):
        real_read = os.read
        notes_inode = (self.root / "notes.txt").stat().st_ino
        changed = False

        def changing_read(fd, size):
            nonlocal changed
            data = real_read(fd, size)
            if data and os.fstat(fd).st_ino == notes_inode and not changed:
                changed = True
                (self.root / "forms" / "draft.txt").write_bytes(b"changed draft\n")
            return data

        with patch.object(self.api.os, "read", side_effect=changing_read):
            self.assertCode(
                "package_changed", self.api.capture, self.root, self.files, self.context
            )

    def test_refuses_parent_symlink_swap_during_read(self):
        real_read = os.read
        changed = False

        def changing_read(fd, size):
            nonlocal changed
            data = real_read(fd, size)
            if data and not changed:
                changed = True
                (self.root / "forms").rename(self.root / "moved")
                (self.root / "forms").symlink_to(self.root / "moved", target_is_directory=True)
            return data

        with patch.object(self.api.os, "read", side_effect=changing_read):
            self.assertCode(
                "package_unsafe_path",
                self.api.capture,
                self.root,
                ["forms/draft.txt"],
                self.context,
            )

    def test_only_read_opens_and_only_selected_files(self):
        (self.root / "unselected-link").symlink_to(self.root / "absent")
        real_open = os.open
        flags_seen = []

        def read_only_open(path, flags, *args, **kwargs):
            flags_seen.append(flags)
            self.assertEqual(
                flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND), 0
            )
            return real_open(path, flags, *args, **kwargs)

        with patch.object(self.api.os, "open", side_effect=read_only_open):
            manifest = self.api.capture(self.root, self.files, self.context)
            self.assertTrue(self.api.verify(self.root, manifest, self.context))
        self.assertTrue(flags_seen)

    def test_empty_file_and_exact_byte_limits(self):
        (self.root / "empty.bin").write_bytes(b"")
        manifest = self.api.capture(self.root, ["empty.bin"], self.context)
        self.assertEqual(manifest["files"][0]["size"], 0)
        self.assertEqual(manifest["files"][0]["sha256"], hashlib.sha256(b"").hexdigest())
        self.assertTrue(self.api.verify(self.root, manifest, self.context))
        with (
            patch.object(self.api, "MAX_FILE_BYTES", 14),
            patch.object(self.api, "MAX_TOTAL_BYTES", 28),
        ):
            self.assertTrue(
                self.api.verify(
                    self.root, self.api.capture(self.root, self.files, self.context), self.context
                )
            )

    def test_digest_is_canonical_and_manifest_can_follow_unchanged_copy(self):
        manifest = self.api.capture(self.root, self.files, self.context)
        payload = {key: value for key, value in manifest.items() if key != "digest"}
        encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        self.assertEqual(manifest["digest"], hashlib.sha256(encoded.encode("ascii")).hexdigest())
        with tempfile.TemporaryDirectory() as temp:
            copied = Path(temp).resolve()
            (copied / "forms").mkdir()
            for name in self.files:
                (copied / name).write_bytes((self.root / name).read_bytes())
            self.assertTrue(self.api.verify(copied, manifest, self.context))

    def test_invalid_root_and_verify_context_are_private(self):
        for root in (None, b"bytes", "", "bad\x00root", self.root / ".."):
            self.assertCode(
                "package_invalid_path", self.api.capture, root, self.files, self.context
            )
        manifest = self.api.capture(self.root, self.files, self.context)
        self.assertCode(
            "package_invalid_context",
            self.api.verify,
            self.root,
            manifest,
            dict(self.context, tax_year=True),
        )
        manifest["context"]["tax_year"] = True
        self.assertCode(
            "package_invalid_manifest", self.api.verify, self.root, manifest, self.context
        )
        with patch.object(self.api.os, "open", side_effect=PermissionError("private-error-text")):
            self.assertCode(
                "package_io_error", self.api.capture, self.root, self.files, self.context
            )

    def test_hashes_in_bounded_chunks(self):
        (self.root / "large.bin").write_bytes(b"z" * 200_000)
        real_read = os.read
        sizes = []

        def bounded_read(fd, size):
            sizes.append(size)
            self.assertLessEqual(size, 65536)
            return real_read(fd, size)

        with patch.object(self.api.os, "read", side_effect=bounded_read):
            manifest = self.api.capture(self.root, ["large.bin"], self.context)
        self.assertGreater(len(sizes), 3)
        self.assertEqual(manifest["files"][0]["sha256"], hashlib.sha256(b"z" * 200_000).hexdigest())


if __name__ == "__main__":
    unittest.main()
