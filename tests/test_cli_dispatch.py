"""Public dispatch contracts; separate from real-process and live-copy tests."""

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from opentax_axi import cli
from opentax_axi.contracts import GuardError, sha256
from opentax_axi.output import scalar
from opentax_axi.storage import write_json


class DispatchTests(unittest.TestCase):
    def invoke(self, *args):
        stream = io.StringIO()
        with redirect_stdout(stream):
            code = cli.main(list(args))
        return code, stream.getvalue()

    def test_live_context_dispatch(self):
        with patch.object(cli.shutil, "which", return_value=None):
            code, text = self.invoke()
        self.assertEqual(code, 0)
        self.assertIn("opentax_available: false", text)
        self.assertIn("selected_return: none", text)

    def test_prepare_passes_exact_context(self):
        prepared = {
            "status": "prepared",
            "plan": "/private/example/plan.json",
            "plan_sha256": "a" * 64,
            "changed_fields": ["amount"],
        }
        with patch.object(cli, "prepare", return_value=prepared) as prepare:
            code, text = self.invoke(
                "prepare",
                "--workspace",
                "work",
                "--binary",
                "tool",
                "--return-id",
                "return",
                "--entry-id",
                "entry",
                "--patch-file",
                "patch",
                "--artifacts",
                "artifacts",
            )
        self.assertEqual(code, 0)
        prepare.assert_called_once_with("work", "tool", "return", "entry", "patch", "artifacts")
        self.assertIn("status: prepared", text)
        self.assertIn("next[2]", text)

    def test_only_verified_requested_outcomes_exit_zero(self):
        for status in [
            "applied_verified",
            "noop_verified",
            "failed_rolled_back",
            "failed_unchanged",
            "recovery_required",
            "in_progress",
        ]:
            verified = status in ("applied_verified", "noop_verified")
            receipt = {
                "status": status,
                "verified": verified,
                "rollback_verified": status in ("failed_rolled_back", "failed_unchanged"),
                "plan_sha256": "a" * 64,
            }
            with (
                self.subTest(status=status),
                patch.object(cli, "apply_plan", return_value=receipt) as apply,
            ):
                code, text = self.invoke("apply", "--plan", "plan", "--approve", "a" * 64)
            self.assertEqual(code, 0 if verified else 1)
            apply.assert_called_once_with("plan", "a" * 64)
            self.assertIn("status: " + status, text)

    def test_bounded_error_dispatch(self):
        for error in [
            GuardError("STALE_PLAN"),
            OSError("private marker"),
            ValueError("private marker"),
        ]:
            with (
                self.subTest(error=type(error).__name__),
                patch.object(cli, "apply_plan", side_effect=error),
            ):
                code, text = self.invoke("apply", "--plan", "plan", "--approve", "hash")
            self.assertEqual(code, 1)
            self.assertNotIn("private marker", text)
            self.assertIn("status: error", text)

    def test_settled_recovery_never_reads_as_the_requested_change(self):
        for outcome, verified, rolled_back in [
            ("applied_verified", True, False),
            ("failed_rolled_back", False, True),
            ("accepted_unverified", False, False),
        ]:
            receipt = {
                "status": outcome,
                "verified": verified,
                "rollback_verified": rolled_back,
                "plan_sha256": "a" * 64,
            }
            with (
                self.subTest(outcome=outcome),
                patch.object(cli, "recover", return_value=receipt) as recover,
            ):
                code, text = self.invoke(
                    *("recover", "--plan", "plan", "--approve", "a" * 64),
                    *("--restore", "b" * 64),
                )
            self.assertEqual(code, 0)
            recover.assert_called_once_with("plan", "a" * 64, restore="b" * 64, accept_current=None)
            self.assertIn("status: recovery_settled", text)
            self.assertIn("outcome: " + outcome, text)

    def test_unresolved_outcomes_point_to_recovery_not_a_new_plan(self):
        receipt = {
            "status": "recovery_required",
            "verified": False,
            "rollback_verified": False,
            "plan_sha256": "a" * 64,
        }
        with patch.object(cli, "apply_plan", return_value=receipt):
            _, applied = self.invoke("apply", "--plan", "plan", "--approve", "a" * 64)
        with patch.object(cli, "recover", side_effect=GuardError("UNRELATED_DRIFT")):
            _, refused = self.invoke("recover", "--plan", "plan", "--approve", "a" * 64)
        for text in (applied, refused):
            self.assertIn("opentax-guard recover --help", text)
            self.assertNotIn("prepare --help", text)

    def test_interlock_names_the_unresolved_plan(self):
        error = GuardError("UNRESOLVED_APPLY", plan_sha256="b" * 64)
        with patch.object(cli, "apply_plan", side_effect=error):
            code, text = self.invoke("apply", "--plan", "plan", "--approve", "a" * 64)
        self.assertEqual(code, 1)
        self.assertIn("code: UNRESOLVED_APPLY", text)
        self.assertIn("plan_sha256: " + "b" * 64, text)
        self.assertIn("opentax-guard recover --help", text)

    def test_receipt_is_historical_and_hash_bound(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary).resolve()
            plan = directory / "plan.json"
            write_json(plan, {"example": "public fixture"})
            digest = sha256(plan.read_bytes())
            receipt = {
                "status": "applied_verified",
                "verified": True,
                "rollback_verified": False,
                "plan_sha256": digest,
            }
            write_json(directory / "receipt.json", receipt)
            code, text = self.invoke("receipt", "--plan", str(plan))
            self.assertEqual(code, 0)
            self.assertIn("historical_receipt: true", text)
            plan.write_text("changed")
            code, text = self.invoke("receipt", "--plan", str(plan))
            self.assertEqual(code, 1)
            self.assertIn("INVALID_RECEIPT", text)

    def test_corrupt_receipt_flag_cannot_echo_private_text(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary).resolve()
            plan = directory / "plan.json"
            write_json(plan, {"example": "public fixture"})
            write_json(
                directory / "receipt.json",
                {
                    "status": "applied_verified",
                    "verified": "PRIVATE_IDENTITY_MARKER",
                    "rollback_verified": False,
                    "plan_sha256": sha256(plan.read_bytes()),
                },
            )
            code, text = self.invoke("receipt", "--plan", str(plan))
            self.assertEqual(code, 1)
            self.assertNotIn("PRIVATE_IDENTITY_MARKER", text)

    def test_usage_remains_stdout_without_echo(self):
        stream = io.StringIO()
        with redirect_stdout(stream), self.assertRaises(SystemExit) as error:
            cli.main(["not-a-command-private-marker"])
        self.assertEqual(error.exception.code, 2)
        self.assertNotIn("private-marker", stream.getvalue())
        self.assertIn("code: USAGE", stream.getvalue())

    def test_scalar_encoding_is_unambiguous(self):
        self.assertEqual(scalar("simple"), "simple")
        self.assertEqual(scalar("true"), '"true"')
        self.assertEqual(scalar("false"), '"false"')
        self.assertEqual(scalar("null"), '"null"')
        self.assertEqual(scalar('quoted"value'), '"quoted\\"value"')
        self.assertEqual(scalar("line\nbreak"), '"line\\nbreak"')
        self.assertEqual(scalar(False), "false")


if __name__ == "__main__":
    unittest.main()
