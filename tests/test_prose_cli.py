"""Synthetic subprocess checks; never collect evidence or invoke a model."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from opentax_axi import prose_study as study
from opentax_axi.storage import write_exclusive, write_json


class ProseCLITests(unittest.TestCase):
    script = Path(__file__).resolve().parents[1] / "scripts/prose-study"

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name).resolve()

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(self.script), *args],
            cwd=self.directory,
            capture_output=True,
            text=True,
            timeout=10,
        )

    def assert_private_error(self, result, exit_code, code):
        self.assertEqual(result.returncode, exit_code)
        self.assertIn("status: error", result.stdout)
        self.assertIn("code: " + code, result.stdout)
        self.assertNotIn("PRIVATE_SENTINEL", result.stdout + result.stderr)
        self.assertEqual(result.stderr, "")

    def test_unknown_and_malformed_arguments_do_not_echo_private_values(self):
        run = self.directory / "PRIVATE_SENTINEL-run"
        for args in [
            ["PRIVATE_SENTINEL-command"],
            ["status", "--PRIVATE_SENTINEL-option"],
            ["run", "--run", str(run), "--phase", "PRIVATE_SENTINEL-phase"],
            ["status", "--run", str(run), "PRIVATE_SENTINEL-extra"],
        ]:
            with self.subTest(args=args):
                self.assert_private_error(self.run_cli(*args), 2, "USAGE")
                self.assertFalse(run.exists())

    def test_missing_run_fails_without_creating_state(self):
        run = self.directory / "PRIVATE_SENTINEL-missing-run"
        result = self.run_cli("status", "--run", str(run))
        self.assert_private_error(result, 1, "STUDY_FAILED")
        self.assertFalse(run.exists())
        self.assertEqual(list(self.directory.iterdir()), [])

    def configured_run(self, stage="planned", phase="baseline"):
        run = self.directory / "PRIVATE_SENTINEL-run"
        observer = self.directory / "observer"
        run.mkdir(mode=0o700)
        observer.mkdir(mode=0o700)
        write_json(run / "config.json", {"synthetic": "PRIVATE_SENTINEL-config"})
        write_json(run / "observer.json", {"directory": str(observer)})
        write_json(run / "status.json", {"stage": stage, "phase": phase})
        return run, observer

    def assert_blocked(self, run, observer):
        state = json.loads((run / "status.json").read_text())
        self.assertEqual(state["stage"], "blocked")
        self.assertEqual(state["phase"], "baseline")
        self.assertEqual(state["attempted"], 0)
        self.assertEqual(state["completed"], 0)
        page = (observer / "index.html").read_text()
        self.assertIn("blocked", page)
        self.assertNotIn("PRIVATE_SENTINEL", page)
        self.assertFalse((run / "episodes").exists())
        self.assertFalse((run / "packets.json").exists())

    def test_malformed_status_marks_configured_run_blocked_without_leakage(self):
        run, observer = self.configured_run()
        status = run / "status.json"
        status.write_text('{"PRIVATE_SENTINEL":')
        result = self.run_cli("status", "--run", str(run))
        self.assert_private_error(result, 1, "STUDY_FAILED")
        self.assert_blocked(run, observer)
        self.assertEqual(
            json.loads((run / "config.json").read_text()),
            {"synthetic": "PRIVATE_SENTINEL-config"},
        )

    def test_stale_code_freeze_refuses_guidance_copy_and_marks_blocked(self):
        run, observer = self.configured_run()
        write_json(
            run / "input-freeze.json",
            {"run_id": run.name, "code": {}, "files": {}},
        )
        write_json(run / "baseline.complete.json", {})
        guidance = self.directory / "PRIVATE_SENTINEL-guidance.txt"
        guidance.write_bytes(b"PRIVATE_SENTINEL synthetic reporting guidance\n")
        result = self.run_cli("freeze", "--run", str(run), "--guidance", str(guidance))
        self.assert_private_error(result, 1, "STUDY_FAILED")
        self.assert_blocked(run, observer)
        self.assertEqual(guidance.read_bytes(), b"PRIVATE_SENTINEL synthetic reporting guidance\n")
        self.assertFalse((run / "candidate-guidance.txt").exists())
        self.assertFalse((run / "guidance-freeze.json").exists())

    def test_integrity_failure_keeps_the_recorded_phase(self):
        run, observer = self.configured_run(phase="development")
        write_json(
            run / "input-freeze.json",
            {"run_id": run.name, "code": {}, "files": {}},
        )
        write_json(run / "baseline.complete.json", {})
        guidance = self.directory / "PRIVATE_SENTINEL-guidance.txt"
        guidance.write_bytes(b"PRIVATE_SENTINEL synthetic reporting guidance\n")
        result = self.run_cli("freeze", "--run", str(run), "--guidance", str(guidance))
        self.assert_private_error(result, 1, "STUDY_FAILED")
        state = json.loads((run / "status.json").read_text())
        self.assertEqual(state["stage"], "blocked")
        self.assertEqual(state["phase"], "development")
        page = (observer / "index.html").read_text()
        self.assertIn("Now: blocked", page)
        self.assertIn("Phase: development", page)
        self.assertNotIn("PRIVATE_SENTINEL", page)
        self.assertFalse((run / "candidate-guidance.txt").exists())

    def assert_refused(self, run, observer, code, *args):
        before = (run / "status.json").read_bytes()
        self.assert_private_error(self.run_cli(*args, "--run", str(run)), 1, code)
        self.assertEqual((run / "status.json").read_bytes(), before)
        self.assertFalse((observer / "index.html").exists())

    def test_out_of_order_phase_is_refused_and_run_stays_usable(self):
        run, observer = self.configured_run()
        self.assert_refused(run, observer, "BASELINE_REQUIRED", "run", "--phase", "development")
        self.assertFalse((run / "development.started.json").exists())

    def test_missing_review_file_is_refused_and_run_stays_usable(self):
        run, observer = self.configured_run()
        missing = self.directory / "PRIVATE_SENTINEL-missing-judgments.json"
        self.assert_refused(
            run, observer, "REVIEW_FILE_UNREADABLE", "reviews", "--file", str(missing)
        )
        self.assertFalse((run / "reviews").exists())

    def test_repeated_guidance_freeze_is_refused_and_keeps_frozen_guidance(self):
        run, observer = self.configured_run()
        write_json(run / "packets.json", [])
        write_exclusive(run / "baseline-guidance.txt", b"synthetic baseline guidance\n")
        study.freeze_inputs(run)
        write_json(run / "baseline.complete.json", {})
        write_exclusive(run / "candidate-guidance.txt", b"synthetic frozen guidance\n")
        write_json(run / "guidance-freeze.json", {"holdout_opened": False})
        names = ("candidate-guidance.txt", "guidance-freeze.json")
        frozen = [(run / name).read_bytes() for name in names]
        guidance = self.directory / "PRIVATE_SENTINEL-guidance.txt"
        guidance.write_bytes(b"PRIVATE_SENTINEL synthetic replacement guidance\n")
        self.assert_refused(
            run, observer, "GUIDANCE_ALREADY_FROZEN", "freeze", "--guidance", str(guidance)
        )
        self.assertEqual([(run / name).read_bytes() for name in names], frozen)

    def test_blocked_run_refuses_inference(self):
        run, observer = self.configured_run(stage="blocked")
        self.assert_refused(run, observer, "STUDY_BLOCKED", "run", "--phase", "baseline")
        self.assertFalse((run / "baseline.started.json").exists())
        self.assertFalse((run / "episodes").exists())
        result = self.run_cli("status", "--run", str(run))
        self.assertEqual(result.returncode, 0)
        self.assertIn("stage: blocked", result.stdout)
        self.assertNotIn("PRIVATE_SENTINEL", result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
