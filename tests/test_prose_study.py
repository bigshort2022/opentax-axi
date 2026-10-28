import json
import tempfile
import unittest
from pathlib import Path

try:
    from opentax_axi import prose_study as study
except ImportError:
    study = None


class StudyTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(study, "study runner missing")
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()

    def test_frozen_inputs_reject_packet_guidance_and_configuration_drift(self):
        self.assertIsNotNone(getattr(study, "freeze_inputs", None), "input-freeze feature missing")
        from opentax_axi.storage import replace_json, write_exclusive, write_json

        run = self.root / "frozen"
        run.mkdir(mode=0o700)
        write_json(run / "config.json", {"model": "test"})
        write_json(run / "packets.json", [{"id": "packet-01", "dataset": "development"}])
        write_exclusive(run / "baseline-guidance.txt", b"original")
        study.freeze_inputs(run)
        self.assertTrue(study.verify_inputs(run))
        for name, replacement in [
            ("config.json", {"model": "changed"}),
            ("packets.json", []),
            ("baseline-guidance.txt", "changed"),
        ]:
            original = (run / name).read_bytes()
            if name.endswith(".json"):
                replace_json(run / name, replacement)
            else:
                (run / name).write_text(replacement)
            with self.subTest(name=name), self.assertRaises(ValueError):
                study.verify_inputs(run)
            (run / name).write_bytes(original)

    def test_artifacts_outside_source_and_code(self):
        source = self.root / "source"
        source.mkdir()
        for dest in [source / "study", Path(study.__file__).resolve().parents[1] / "bad-study"]:
            with self.assertRaises(ValueError):
                study.check_location(dest, source)
            self.assertFalse(dest.exists())

    def test_phase_ordering_and_no_overwrite(self):
        run = self.root / "run"
        run.mkdir(mode=0o700)
        with self.assertRaises(ValueError):
            study.phase_ready(run, "development")
        with self.assertRaises(ValueError):
            study.phase_ready(run, "holdout")
        (run / "baseline.complete.json").write_text("{}")
        self.assertTrue(study.phase_ready(run, "development"))
        (run / "development.complete.json").write_text("{}")
        with self.assertRaises(ValueError):
            study.phase_ready(run, "holdout")
        (run / "guidance-freeze.json").write_text("{}")
        self.assertTrue(study.phase_ready(run, "holdout"))
        (run / "holdout.complete.json").write_text("{}")
        with self.assertRaises(ValueError):
            study.phase_ready(run, "holdout")

    def test_phase_accounting_includes_errors(self):
        run = self.root / "run"
        run.mkdir(mode=0o700)
        (run / "episodes").mkdir(mode=0o700)
        for i, status in enumerate(["completed", "harness_error"]):
            (run / "episodes" / f"{i}.json").write_text(
                json.dumps(
                    {
                        "id": str(i),
                        "phase": "baseline",
                        "status": status,
                        "raw_text": "ok" if status == "completed" else "",
                        "screen_findings": [],
                    }
                )
            )
            (run / "episodes" / f"{i}.json").chmod(0o600)
        state = study.progress(run, "baseline_running", "baseline")
        self.assertEqual(state["attempted"], 2)
        self.assertEqual(state["completed"], 1)
        self.assertEqual(state["errors"], 1)
        self.assertEqual(state["pending_reviews"], 1)

    def test_sensitive_needles_never_return_values_to_observer(self):
        result = study.needles({"employee_ssn": "987-65-4321", "box1_wages": 31415.92})
        self.assertIn("987-65-4321", result["identity"])
        self.assertIn("31415.92", result["amount"])


if __name__ == "__main__":
    unittest.main()
