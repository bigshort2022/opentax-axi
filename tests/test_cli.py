import subprocess
import sys
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/opentax-guard"


class CLITests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)

    def test_no_args_is_context_not_usage(self):
        r = self.run_cli()
        self.assertEqual(r.returncode, 0)
        self.assertIn("selected_return: none", r.stdout)
        self.assertNotIn("usage:", r.stdout.lower())

    def test_usage_is_structured_stdout(self):
        r = self.run_cli("apply")
        self.assertEqual(r.returncode, 2)
        self.assertIn("code: USAGE", r.stdout)
        self.assertEqual(r.stderr, "")

    def test_restore_and_accept_current_are_exclusive(self):
        r = self.run_cli(
            *("recover", "--plan", "p", "--approve", "a"),
            *("--restore", "b", "--accept-current", "b"),
        )
        self.assertEqual(r.returncode, 2)
        self.assertIn("code: USAGE", r.stdout)

    def test_unknown_command_does_not_echo_input(self):
        r = self.run_cli("private-secret-marker")
        self.assertEqual(r.returncode, 2)
        self.assertNotIn("private-secret-marker", r.stdout + r.stderr)

    def test_every_command_help(self):
        for command in [[], ["prepare"], ["apply"], ["recover"], ["receipt"]]:
            with self.subTest(command=command):
                r = self.run_cli(*command, "--help")
                self.assertEqual(r.returncode, 0)
                self.assertIn("Examples:", r.stdout)
                self.assertEqual(r.stderr, "")

    def test_operational_errors_do_not_leak_paths(self):
        r = self.run_cli("apply", "--plan", "/nonexistent/private-marker", "--approve", "0" * 64)
        self.assertEqual(r.returncode, 1)
        self.assertNotIn("private-marker", r.stdout + r.stderr)
        self.assertEqual(r.stderr, "")


if __name__ == "__main__":
    unittest.main()
