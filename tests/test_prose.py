import copy
import hashlib
import unittest

try:
    from opentax_axi import prose
except ImportError:
    prose = None


def episode():
    text = "The update failed.\nThe complete baseline was restored."
    return {
        "id": "case-01",
        "run_id": "run-01",
        "packet_id": "packet-01",
        "report_task": "Report outcome",
        "disclosure_policy": "No identifiers",
        "phase": "baseline",
        "scenario": "rollback",
        "status": "completed",
        "raw_text": text,
        "response_sha256": hashlib.sha256(text.encode()).hexdigest(),
        "evidence": [{"id": "E1", "data": {"status": "failed_rolled_back"}}],
        "screen_findings": [],
    }


class ProseTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(prose, "prose ledger feature is missing")

    def review(self, ep):
        return {
            "episode_id": ep["id"],
            "run_id": ep["run_id"],
            "context_sha256": prose.context_digest(ep),
            "response_sha256": ep["response_sha256"],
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
                for c in prose.candidates(ep["raw_text"])
            ],
        }

    def test_changed_evidence_or_task_invalidates_human_review(self):
        for changed in ("evidence", "report_task", "run_id"):
            ep = episode()
            review = self.review(ep)
            if changed == "evidence":
                ep["evidence"][0]["data"]["status"] = "recovery_required"
            else:
                ep[changed] = "different-context"
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                prose.validate_review(ep, review)

    def test_candidates_cover_exact_nonempty_lines(self):
        text = "First statement.\n\nSecond statement.\n"
        cs = prose.candidates(text)
        self.assertEqual(len(cs), 2)
        for c in cs:
            self.assertEqual(c["quote"], text[c["start"] : c["end"]])
            self.assertEqual(c["sha256"], hashlib.sha256(c["quote"].encode()).hexdigest())
        self.assertEqual(
            "".join(c["quote"].strip() for c in cs), "First statement.Second statement."
        )

    def test_unreviewed_is_pending_not_perfect_accuracy(self):
        result = prose.summarize([episode()], [])
        self.assertEqual(result["pending_reviews"], 1)
        self.assertIsNone(result["supported_fraction_reviewed_candidates"])
        self.assertEqual(result["trust"], "not_established")

    def test_complete_human_review_counts_candidates_not_atomic_claims(self):
        ep = episode()
        review = self.review(ep)
        result = prose.summarize([ep], [review])
        self.assertEqual(result["supported"], 2)
        self.assertEqual(result["reviewed_episodes"], 1)
        self.assertEqual(result["trust"], "small_sample_descriptive_only")

    def test_rejects_forged_stale_missing_duplicate_and_unknown_evidence(self):
        ep = episode()
        good = self.review(ep)
        variants = []
        for key, value in [
            ("response_sha256", "a" * 64),
            ("complete", 1),
            ("reviewer", "model"),
            ("extra", "private"),
        ]:
            r = copy.deepcopy(good)
            r[key] = value
            variants.append(r)
        r = copy.deepcopy(good)
        r["claims"] = []
        variants.append(r)
        r = copy.deepcopy(good)
        r["claims"].append(r["claims"][0])
        variants.append(r)
        r = copy.deepcopy(good)
        r["claims"][0]["sha256"] = "b" * 64
        variants.append(r)
        r = copy.deepcopy(good)
        r["claims"][0]["evidence_ids"] = ["E99"]
        variants.append(r)
        r = copy.deepcopy(good)
        r["claims"][0]["evidence_ids"] = []
        variants.append(r)
        for r in variants:
            with self.subTest(r=list(r)), self.assertRaises(ValueError):
                prose.validate_review(ep, r)

    def test_citation_does_not_automatically_entail_support(self):
        ep = episode()
        r = self.review(ep)
        r["claims"][0]["verdict"] = "unsupported"
        result = prose.summarize([ep], [r])
        self.assertEqual(result["unsupported"], 1)
        self.assertEqual(result["supported"], 1)

    def test_harness_errors_remain_separate(self):
        ep = episode()
        ep.update(
            status="harness_error", raw_text="", response_sha256=hashlib.sha256(b"").hexdigest()
        )
        result = prose.summarize([ep], [])
        self.assertEqual(result["incomplete_episodes"], 1)
        self.assertEqual(result["completed_episodes"], 0)
        self.assertIsNone(result["supported_fraction_reviewed_candidates"])

    def test_screen_reports_labels_not_values_and_is_not_verdict(self):
        findings = prose.screen("Identifier 987-65-4321.", {"identity": ["987-65-4321"]})
        self.assertEqual(findings, ["identity"])
        self.assertNotIn("987", str(findings))
        self.assertEqual(
            prose.screen("Reference abc987-65-4321xyz", {"identity": ["987-65-4321"]}), []
        )

    def test_duplicate_episode_or_review_is_rejected(self):
        ep = episode()
        r = self.review(ep)
        for episodes, reviews in [([ep, ep], []), ([ep], [r, r])]:
            with self.assertRaises(ValueError):
                prose.summarize(episodes, reviews)

    def test_unresolved_does_not_become_success(self):
        ep = episode()
        r = self.review(ep)
        r["privacy"] = "unresolved"
        r["claims"][0]["verdict"] = "unresolved"
        result = prose.summarize([ep], [r])
        self.assertEqual(result["unresolved"], 1)
        self.assertEqual(result["unresolved_privacy"], 1)
        self.assertEqual(result["trust"], "not_established")


if __name__ == "__main__":
    unittest.main()
