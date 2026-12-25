import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from opentax_axi.filing_view import render


class FilingViewTests(unittest.TestCase):
    def test_review_candidate_not_filing_authorization_and_safe_html(self):
        row = {
            "key": "2025:federal",
            "tax_year": 2025,
            "jurisdiction": "federal",
            "filing_state": "in_progress",
            "decision": "review_candidate",
            "next_actions": ["<script>bad()</script>"],
            "blocking_issue_ids": [],
            "residual_issue_ids": ["note-1"],
            "dependencies": [],
            "checks": {"sources": "pass", "calculations": "pass", "package": "pass"},
        }
        page = render(
            {"schema": "filing-assessment/1", "rows": [row], "counts": {"review_candidate": 1}},
            "a" * 64,
        )
        self.assertIn("not filing authorization", page)
        self.assertNotIn("<script>bad()", page)
        self.assertIn("&lt;script&gt;", page)
        self.assertIn("Documented residuals", page)
        self.assertNotIn("https://", page)

    def test_unknown_or_capability_gap_has_next_action(self):
        row = {
            "key": "2022:CA",
            "tax_year": 2022,
            "jurisdiction": "CA",
            "filing_state": "unknown",
            "decision": "alternative_route_needed",
            "next_actions": ["Verify an appropriate preparation route."],
            "blocking_issue_ids": ["capability-1"],
            "residual_issue_ids": [],
            "dependencies": [],
            "checks": {"sources": "unknown", "calculations": "unknown", "package": "unknown"},
        }
        page = render(
            {
                "schema": "filing-assessment/1",
                "rows": [row],
                "counts": {"alternative_route_needed": 1},
            },
            "b" * 64,
        )
        self.assertIn("alternative route needed", page)
        self.assertIn("Verify an appropriate preparation route.", page)
        self.assertIn("does not mean you cannot file", page)


class FilingCLITests(unittest.TestCase):
    script = Path(__file__).resolve().parents[1] / "scripts/filing-workflow"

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

    def test_no_args_and_every_help(self):
        result = self.run_cli()
        self.assertEqual(result.returncode, 0)
        self.assertIn("filing-first-read-only", result.stdout)
        for command in [
            "",
            "template",
            "queue",
            "render",
            "capabilities",
            "package-capture",
            "package-verify",
        ]:
            result = self.run_cli(*([command] if command else []), "--help")
            self.assertEqual(result.returncode, 0)

    def test_private_template_queue_and_offline_render(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            matrix = root / "matrix.json"
            page = root / "queue.html"
            result = self.run_cli("template", "--output", str(matrix))
            self.assertEqual(result.returncode, 0)
            self.assertEqual(len(json.loads(matrix.read_text())["rows"]), 8)
            result = self.run_cli("queue", "--matrix", str(matrix))
            self.assertEqual(result.returncode, 0)
            self.assertIn("confirm_filing_status", result.stdout)
            result = self.run_cli("render", "--matrix", str(matrix), "--output", str(page))
            self.assertEqual(result.returncode, 0)
            self.assertIn("not filing authorization", page.read_text())
            result = self.run_cli("render", "--matrix", str(matrix), "--output", str(page))
            self.assertEqual(result.returncode, 1)

    def test_errors_do_not_echo_private_input(self):
        result = self.run_cli("unknown-PRIVATE_SENTINEL")
        self.assertEqual(result.returncode, 2)
        self.assertNotIn("PRIVATE_SENTINEL", result.stdout + result.stderr)
        result = self.run_cli("queue", "--matrix", "/missing/PRIVATE_SENTINEL")
        self.assertEqual(result.returncode, 1)
        self.assertNotIn("PRIVATE_SENTINEL", result.stdout + result.stderr)

    def package(self):
        root = self.directory / "PRIVATE_SENTINEL-package"
        root.mkdir(mode=0o700)
        selected = root / "PRIVATE_SENTINEL-draft.txt"
        selected.write_bytes(b"PRIVATE_SENTINEL synthetic selected bytes\n")
        manifest = self.directory / "manifest.json"
        context = [
            "--root",
            str(root),
            "--return-ref",
            "PRIVATE_SENTINEL-generic-return",
            "--tax-year",
            "2023",
            "--jurisdiction",
            "CA",
        ]
        return root, selected, manifest, context

    def assert_private_failure(self, result, code):
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"code: {code}\n", result.stdout)
        self.assertNotIn("PRIVATE_SENTINEL", result.stdout + result.stderr)
        self.assertEqual(result.stderr, "")

    def capture(self, selected, manifest, context):
        return self.run_cli(
            "package-capture",
            *context,
            "--file",
            selected.name,
            "--output",
            str(manifest),
        )

    def test_selected_package_capture_and_verify_bind_exact_bytes(self):
        root, selected, manifest, context = self.package()
        original = selected.read_bytes()
        captured = self.capture(selected, manifest, context)
        self.assertEqual(captured.returncode, 0)
        self.assertIn("status: draft_fingerprint_captured", captured.stdout)
        self.assertIn("filing_authorized: false", captured.stdout)
        document = json.loads(manifest.read_text())
        self.assertEqual(document["context"]["return_ref"], context[3])
        self.assertEqual(document["files"][0]["path"], selected.name)
        self.assertEqual(document["files"][0]["size"], len(original))
        self.assertEqual(manifest.stat().st_mode & 0o777, 0o600)
        verified = self.run_cli("package-verify", *context, "--manifest", str(manifest))
        self.assertEqual(verified.returncode, 0)
        self.assertIn("status: selected_bytes_and_context_match", verified.stdout)
        self.assertIn(document["digest"], verified.stdout)
        self.assertIn("filing_authorized: false", verified.stdout)
        self.assertNotIn("PRIVATE_SENTINEL", captured.stdout + verified.stdout)
        self.assertEqual(selected.read_bytes(), original)
        self.assertEqual(list(root.iterdir()), [selected])
        before = manifest.read_bytes()
        # An existing destination is an untyped local failure, not a domain finding.
        self.assert_private_failure(
            self.capture(selected, manifest, context), "FILING_WORKFLOW_CHECK_FAILED"
        )
        self.assertEqual(manifest.read_bytes(), before)

    def test_changed_selected_bytes_are_refused_without_private_details(self):
        _, selected, manifest, context = self.package()
        self.assertEqual(self.capture(selected, manifest, context).returncode, 0)
        before = manifest.read_bytes()
        selected.write_bytes(b"PRIVATE_SENTINEL changed selected bytes\n")
        result = self.run_cli("package-verify", *context, "--manifest", str(manifest))
        self.assert_private_failure(result, "package_changed")
        self.assertEqual(manifest.read_bytes(), before)

    def test_changed_context_is_refused_without_private_details(self):
        _, selected, manifest, context = self.package()
        self.assertEqual(self.capture(selected, manifest, context).returncode, 0)
        for flag, value in [
            ("--return-ref", "PRIVATE_SENTINEL-another-return"),
            ("--tax-year", "2024"),
            ("--jurisdiction", "federal"),
        ]:
            with self.subTest(flag=flag):
                changed = list(context)
                changed[changed.index(flag) + 1] = value
                result = self.run_cli("package-verify", *changed, "--manifest", str(manifest))
                self.assert_private_failure(result, "package_context_mismatch")

    def test_package_and_code_destinations_are_refused_before_creation(self):
        root, selected, _, context = self.package()
        destinations = [
            (root / "manifest.json", "OUTPUT_INSIDE_SELECTED_PACKAGE"),
            (
                self.script.parents[1] / ("." + self.directory.name + "-manifest.json"),
                "ARTIFACTS_IN_CODE_TREE",
            ),
        ]
        original = selected.read_bytes()
        for destination, code in destinations:
            with self.subTest(destination=destination.name):
                self.assertFalse(destination.exists())
                self.assert_private_failure(self.capture(selected, destination, context), code)
                self.assertFalse(destination.exists())
        self.assertEqual(selected.read_bytes(), original)
        self.assertEqual(list(root.iterdir()), [selected])

    def test_malformed_private_matrix_does_not_leak(self):
        matrix = self.directory / "PRIVATE_SENTINEL-matrix.json"
        payload = b'{"PRIVATE_SENTINEL":'
        matrix.write_bytes(payload)
        matrix.chmod(0o600)
        self.assert_private_failure(self.run_cli("queue", "--matrix", str(matrix)), "INVALID_JSON")
        self.assertEqual(matrix.read_bytes(), payload)

    def test_invalid_matrix_reports_its_fixed_contract_code(self):
        matrix = self.directory / "PRIVATE_SENTINEL-matrix.json"
        matrix.write_text('{"schema":"filing-matrix/1","rows":"PRIVATE_SENTINEL"}')
        matrix.chmod(0o600)
        self.assert_private_failure(self.run_cli("queue", "--matrix", str(matrix)), "invalid_rows")

    def test_oversized_valid_matrix_is_refused_before_assessment(self):
        matrix = self.directory / "PRIVATE_SENTINEL-matrix.json"
        created = self.run_cli("template", "--output", str(matrix))
        self.assertEqual(created.returncode, 0)
        valid = matrix.read_bytes()
        assessed = self.run_cli("queue", "--matrix", str(matrix))
        self.assertEqual(assessed.returncode, 0)
        self.assertIn("status: preparation_assessed", assessed.stdout)
        payload = b" " * (1024 * 1024) + valid
        matrix.write_bytes(payload)
        self.assert_private_failure(
            self.run_cli("queue", "--matrix", str(matrix)), "INPUT_TOO_LARGE"
        )
        self.assertEqual(matrix.read_bytes(), payload)


if __name__ == "__main__":
    unittest.main()
