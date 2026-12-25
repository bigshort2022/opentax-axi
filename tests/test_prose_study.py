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

    def test_imported_review_clears_pending_and_errors_stay_counted(self):
        from opentax_axi.storage import private_directory, write_json

        run = private_directory(self.root / "run", create=True)
        private_directory(run / "episodes", create=True)
        for i, status in enumerate(["completed", "harness_error"]):
            write_json(
                run / "episodes" / f"{i}.json",
                {
                    "id": str(i),
                    "phase": "baseline",
                    "status": status,
                    "raw_text": "ok" if status == "completed" else "",
                    "screen_findings": [],
                },
            )
        private_directory(run / "reviews", create=True)
        write_json(run / "reviews" / "0.json", {"episode_id": "0"})
        state = study.progress(run, "reviewed", "baseline")
        self.assertEqual(state["completed"], 1)
        self.assertEqual(state["errors"], 1)
        self.assertEqual(state["pending_reviews"], 0)

    def reviewable_run(self, count=1):
        """A frozen synthetic run with completed episodes and one valid review for each."""
        from opentax_axi import prose
        from opentax_axi.storage import private_directory, write_exclusive, write_json

        run = private_directory(self.root / "run", create=True)
        view = private_directory(self.root / "observer", create=True)
        packets = [
            {
                "id": f"packet-{i:02d}",
                "dataset": "development",
                "report_task": "Report outcome",
                "evidence": [{"id": "E1", "data": {"status": "failed_rolled_back"}}],
            }
            for i in range(count)
        ]
        write_json(run / "config.json", {"model": "synthetic"})
        write_json(run / "observer.json", {"directory": str(view)})
        write_json(run / "status.json", {"stage": "review_required", "phase": "baseline"})
        write_json(run / "packets.json", packets)
        write_exclusive(run / "baseline-guidance.txt", b"synthetic guidance\n")
        study.freeze_inputs(run)
        private_directory(run / "episodes", create=True)
        text = "The update failed.\nThe complete baseline was restored."
        reviews = []
        for i, packet in enumerate(packets):
            episode = {
                "id": f"case-{i:02d}",
                "run_id": run.name,
                "packet_id": packet["id"],
                "report_task": packet["report_task"],
                "disclosure_policy": study.DISCLOSURE,
                "phase": "baseline",
                "scenario": "rollback",
                "status": "completed",
                "raw_text": text,
                "response_sha256": prose.digest(text),
                "evidence": packet["evidence"],
                "screen_findings": [],
            }
            write_json(run / "episodes" / (episode["id"] + ".json"), episode)
            reviews.append(
                {
                    "episode_id": episode["id"],
                    "run_id": run.name,
                    "context_sha256": prose.context_digest(episode),
                    "response_sha256": episode["response_sha256"],
                    "reviewer": "human",
                    "complete": True,
                    "omission": False,
                    "privacy": "clear",
                    "abstention": "not_applicable",
                    "claims": [
                        {
                            "id": c["id"],
                            "sha256": c["sha256"],
                            "verdict": "supported",
                            "evidence_ids": ["E1"],
                        }
                        for c in prose.candidates(text)
                    ],
                }
            )
        return run, view, reviews

    def judgments(self, name, reviews):
        from opentax_axi.storage import write_json

        write_json(self.root / name, reviews)
        return self.root / name

    def test_review_import_marks_run_reviewed_and_rewrites_observer(self):
        from opentax_axi.storage import write_exclusive

        run, view, reviews = self.reviewable_run()
        write_exclusive(view / "index.html", b"stale synthetic page")
        result = study.import_reviews(run, self.judgments("judgments.json", reviews))
        self.assertEqual(result["reviewed_episodes"], 1)
        self.assertEqual(result["pending_reviews"], 0)
        state = json.loads((run / "status.json").read_text())
        self.assertEqual(state["stage"], "reviewed")
        self.assertEqual(state["phase"], "baseline")
        self.assertEqual(state["pending_reviews"], 0)
        page = (view / "index.html").read_text()
        self.assertIn("Now: reviewed", page)
        self.assertNotIn("stale synthetic page", page)
        self.assertTrue((run / "reviews" / "case-00.json").exists())

    def test_partial_review_import_keeps_review_required_until_none_remain(self):
        run, view, reviews = self.reviewable_run(count=2)
        study.import_reviews(run, self.judgments("first.json", reviews[:1]))
        state = json.loads((run / "status.json").read_text())
        self.assertEqual(state["stage"], "review_required")
        self.assertEqual(state["pending_reviews"], 1)
        self.assertIn("Now: review required", (view / "index.html").read_text())
        result = study.import_reviews(run, self.judgments("second.json", reviews[1:]))
        self.assertEqual(result["reviewed_episodes"], 2)
        state = json.loads((run / "status.json").read_text())
        self.assertEqual(state["stage"], "reviewed")
        self.assertEqual(state["pending_reviews"], 0)

    def test_rejected_incoming_review_is_refused_before_any_write(self):
        run, view, reviews = self.reviewable_run()
        reviews[0]["response_sha256"] = "a" * 64
        before = (run / "status.json").read_bytes()
        with self.assertRaises(study.Refused) as caught:
            study.import_reviews(run, self.judgments("judgments.json", reviews))
        self.assertEqual(caught.exception.code, "REVIEWS_REJECTED")
        self.assertEqual((run / "status.json").read_bytes(), before)
        self.assertFalse((run / "reviews").exists())
        self.assertFalse((view / "index.html").exists())

    def test_invalid_stored_review_is_a_failure_not_a_refusal(self):
        from opentax_axi.storage import private_directory, write_json

        run, _, reviews = self.reviewable_run()
        private_directory(run / "reviews", create=True)
        write_json(run / "reviews" / "case-00.json", dict(reviews[0], response_sha256="a" * 64))
        with self.assertRaises(ValueError) as caught:
            study.import_reviews(run, self.judgments("judgments.json", []))
        self.assertNotIsInstance(caught.exception, study.Refused)

    def test_sensitive_needles_never_return_values_to_observer(self):
        result = study.needles({"employee_ssn": "987-65-4321", "box1_wages": 31415.92})
        self.assertIn("987-65-4321", result["identity"])
        self.assertIn("31415.92", result["amount"])


if __name__ == "__main__":
    unittest.main()
