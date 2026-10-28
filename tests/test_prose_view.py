import unittest

try:
    from opentax_axi.prose_view import observer, review_board
except ImportError:
    observer = review_board = None


class ProseViewTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(observer, "observer feature missing")

    def test_observer_uses_allowlisted_counts_not_private_extras(self):
        html = observer(
            {
                "stage": "baseline_running",
                "phase": "baseline",
                "attempted": 2,
                "completed": 1,
                "errors": 1,
                "planned": 36,
                "raw_text": "PRIVATE_SENTINEL",
            }
        )
        self.assertNotIn("PRIVATE_SENTINEL", html)
        self.assertIn('http-equiv="refresh"', html)
        self.assertIn("Human review", html)
        self.assertNotIn("https://", html)

    def test_untrusted_stage_or_numeric_payload_rejected(self):
        for values in [
            {"stage": "PRIVATE_SENTINEL"},
            {"stage": "baseline_running", "attempted": "PRIVATE_SENTINEL"},
            {"stage": "baseline_running", "attempted": True},
        ]:
            with self.assertRaises(ValueError):
                observer(values)

    def test_review_board_escapes_raw_text_and_has_no_remote_assets(self):
        ep = {
            "id": "x",
            "run_id": "run-01",
            "packet_id": "packet-01",
            "report_task": "Report",
            "disclosure_policy": "Private",
            "status": "completed",
            "raw_text": "</script><img src=x onerror=alert(1)>",
            "response_sha256": "a" * 64,
            "evidence": [{"id": "E1", "data": {"note": "<script>bad()</script>"}}],
            "screen_findings": [],
        }
        html = review_board([ep])
        self.assertNotIn("<img src=x", html)
        self.assertNotIn("<script>bad()", html)
        self.assertNotIn("https://", html)
        self.assertIn("Download judgments", html)
        self.assertIn("Independent human", html)
        self.assertNotIn("localStorage", html)
        self.assertNotIn("window.lavish", html)
        self.assertIn("sentence", html)


if __name__ == "__main__":
    unittest.main()
