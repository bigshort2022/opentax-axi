import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from opentax_axi.client import Client
from opentax_axi.contracts import GuardError
from opentax_axi.runner import RunResult


class ClientTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve()
        self.client = Client("/usr/bin/true", self.root, self.root / "logs")

    def tearDown(self):
        self.temp.cleanup()

    def test_upstream_network_denied_and_read_calls_cannot_write(self):
        with patch(
            "opentax_axi.client.run_bounded", return_value=RunResult(0, b"opentax 2.0.14\n", b"")
        ) as run:
            self.assertEqual(self.client.version(), "2.0.14")
        argv = run.call_args.args[0]
        self.assertEqual(argv[:2], ["/usr/bin/sandbox-exec", "-p"])
        self.assertIn("(deny network*)", argv[2])
        self.assertIn("(deny file-write*)", argv[2])
        self.assertNotIn("(allow file-write*", argv[2])

    def test_only_selected_return_writable(self):
        rid = "11111111-1111-4111-8111-111111111111"
        with patch("opentax_axi.client.run_bounded", return_value=RunResult(0, b"", b"")) as run:
            self.client.update(rid, "sample_01", {"amount": 2})
        profile = run.call_args.args[0][2]
        self.assertIn(str(self.root / ".state/returns" / rid), profile)
        self.assertEqual(profile.count("(allow file-write*"), 1)

    def test_only_the_update_writer_inherits_the_workspace_lock(self):
        client = Client("/usr/bin/true", self.root, self.root / "locked-logs", writer_lock=7)
        with patch(
            "opentax_axi.client.run_bounded", return_value=RunResult(0, b"opentax 2.0.14\n", b"")
        ) as run:
            client.version()
            client.update("11111111-1111-4111-8111-111111111111", "sample_01", {"amount": 2})
        self.assertEqual([call.kwargs["keep_fds"] for call in run.call_args_list], [(), (7,)])

    def test_retry_appends_to_logs_left_by_a_refused_attempt(self):
        with patch(
            "opentax_axi.client.run_bounded", return_value=RunResult(0, b"opentax 2.0.14\n", b"")
        ):
            self.client.version()
            Client("/usr/bin/true", self.root, self.root / "logs").version()
        self.assertEqual(
            sorted(path.name for path in (self.root / "logs").iterdir()), ["001.json", "002.json"]
        )

    def test_cli_failure_sanitized(self):
        with patch(
            "opentax_axi.client.run_bounded", return_value=RunResult(1, b"", b"PRIVATE_VALUE")
        ):
            with self.assertRaises(GuardError) as ctx:
                self.client.version()
        self.assertEqual(str(ctx.exception), "CLI_FAILED")

    def test_timeout_is_not_success(self):
        with patch(
            "opentax_axi.client.run_bounded", return_value=RunResult(-9, b"", b"", "CLI_TIMEOUT")
        ):
            with self.assertRaises(GuardError) as ctx:
                self.client.version()
        self.assertEqual(str(ctx.exception), "CLI_TIMEOUT")

    def test_logging_failure_cannot_erase_uncertain_cleanup(self):
        with (
            patch(
                "opentax_axi.client.run_bounded",
                return_value=RunResult(-9, b"", b"", "CLI_CLEANUP_UNCERTAIN"),
            ),
            patch("opentax_axi.client.write_json", side_effect=OSError("injected log failure")),
        ):
            with self.assertRaises(GuardError) as ctx:
                self.client.version()
        self.assertEqual(ctx.exception.code, "CLI_CLEANUP_UNCERTAIN")
        self.assertFalse(ctx.exception.recovery_allowed)

    def test_no_isolation_fails_closed(self):
        with patch("opentax_axi.client.Path.is_file", return_value=False):
            with self.assertRaises(GuardError) as ctx:
                self.client.version()
        self.assertEqual(str(ctx.exception), "ISOLATION_UNAVAILABLE")


if __name__ == "__main__":
    unittest.main()
