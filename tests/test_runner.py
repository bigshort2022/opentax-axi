import selectors
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from opentax_axi.runner import run_bounded


class RunnerTests(unittest.TestCase):
    def run_python(self, code, **options):
        return run_bounded(
            [sys.executable, "-c", code], cwd="/", timeout=3, max_output=4096, **options
        )

    def test_success_and_nonzero_are_not_conflated(self):
        r = self.run_python('import sys;print("ok");sys.stderr.write("err");sys.exit(7)')
        self.assertEqual(r.returncode, 7)
        self.assertEqual(r.fault, None)
        self.assertEqual(r.stdout, b"ok\n")
        self.assertEqual(r.stderr, b"err")

    def test_only_requested_descriptors_reach_the_child(self):
        code = "import os,sys;os.fstat(int(sys.argv[1]));print('inherited')"
        with tempfile.TemporaryFile() as held:
            argv = [sys.executable, "-c", code, str(held.fileno())]
            kept = run_bounded(argv, cwd="/", timeout=3, max_output=4096, keep_fds=(held.fileno(),))
            dropped = run_bounded(argv, cwd="/", timeout=3, max_output=4096)
        self.assertEqual(kept.stdout, b"inherited\n")
        self.assertNotEqual(dropped.returncode, 0)

    def test_stdout_ingestion_is_bounded(self):
        r = self.run_python('import os\nwhile True:os.write(1,b"x"*65536)')
        self.assertEqual(r.fault, "CLI_OUTPUT_TOO_LARGE")
        self.assertLessEqual(len(r.stdout), 4097)
        self.assertLessEqual(len(r.stderr), 4097)

    def test_stderr_ingestion_is_bounded(self):
        r = self.run_python('import os\nwhile True:os.write(2,b"x"*65536)')
        self.assertEqual(r.fault, "CLI_OUTPUT_TOO_LARGE")
        self.assertLessEqual(len(r.stderr), 4097)

    def test_signal_delivery_without_group_exit_is_uncertain(self):
        with (
            patch("opentax_axi.runner._group_exists", return_value=True),
            patch("opentax_axi.runner._kill_group", return_value=True),
        ):
            r = self.run_python('print("done")')
        self.assertEqual(r.fault, "CLI_CLEANUP_UNCERTAIN")

    def test_pipe_monitor_failure_cleans_up_before_return(self):
        base = selectors.DefaultSelector

        class BrokenSelector(base):
            def select(self, *args):
                raise OSError("injected pipe monitor failure")

        with tempfile.TemporaryDirectory() as directory:
            marker = Path(directory) / "late-write"
            code = f'import time;from pathlib import Path;time.sleep(.5);Path({str(marker)!r}).write_text("bad")'
            with patch("opentax_axi.runner.selectors.DefaultSelector", BrokenSelector):
                r = self.run_python(code)
            self.assertEqual(r.fault, "CLI_IO_FAILED")
            time.sleep(0.7)
            self.assertFalse(marker.exists())

    def test_selector_close_failure_is_a_bounded_outcome(self):
        base = selectors.DefaultSelector

        class BrokenClose(base):
            def close(self):
                super().close()
                raise OSError("injected close failure")

        with patch("opentax_axi.runner.selectors.DefaultSelector", BrokenClose):
            r = self.run_python('print("done")')
        self.assertEqual(r.fault, "CLI_IO_FAILED")

    def test_timeout_is_bounded(self):
        start = time.monotonic()
        r = run_bounded(
            [sys.executable, "-c", "import time;time.sleep(20)"],
            cwd="/",
            timeout=0.15,
            max_output=4096,
        )
        self.assertEqual(r.fault, "CLI_TIMEOUT")
        self.assertLess(time.monotonic() - start, 3)

    def test_descendant_cannot_mutate_after_main_exits(self):
        with tempfile.TemporaryDirectory() as directory:
            marker = Path(directory) / "late-write"
            child = f'import time;from pathlib import Path;time.sleep(.5);Path({str(marker)!r}).write_text("bad")'
            parent = f'import subprocess,sys;subprocess.Popen([sys.executable,"-c",{child!r}],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)'
            r = self.run_python(parent)
            self.assertEqual(r.fault, "CLI_DESCENDANTS_REMAINED")
            time.sleep(0.7)
            self.assertFalse(marker.exists())

    def test_timeout_kills_descendants_holding_pipes(self):
        with tempfile.TemporaryDirectory() as directory:
            marker = Path(directory) / "late-write"
            child = f'import time;from pathlib import Path;time.sleep(.5);Path({str(marker)!r}).write_text("bad")'
            parent = f'import subprocess,sys,time;subprocess.Popen([sys.executable,"-c",{child!r}]);time.sleep(10)'
            r = run_bounded([sys.executable, "-c", parent], cwd="/", timeout=0.15, max_output=4096)
            self.assertEqual(r.fault, "CLI_TIMEOUT")
            time.sleep(0.7)
            self.assertFalse(marker.exists())


if __name__ == "__main__":
    unittest.main()
