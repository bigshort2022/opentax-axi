import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/live-guard-check"


class LiveHarnessIsolationTests(unittest.TestCase):
    def test_no_artifact_creation_inside_source_or_code_tree(self):
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary).resolve() / "source"
            (source / ".state").mkdir(parents=True)
            destinations = [
                source / "test-artifacts",
                SCRIPT.parents[1] / (".blocked-copy-" + uuid4().hex),
            ]
            for destination in destinations:
                try:
                    result = subprocess.run(
                        [
                            sys.executable,
                            str(SCRIPT),
                            "--source-workspace",
                            str(source),
                            "--binary",
                            "/usr/bin/true",
                            "--return-id",
                            "11111111-1111-4111-8111-111111111111",
                            "--entry-id",
                            "sample_01",
                            "--field",
                            "amount",
                            "--artifacts",
                            str(destination),
                        ],
                        capture_output=True,
                        text=True,
                        timeout=10,
                    )
                    self.assertNotEqual(result.returncode, 0)
                    self.assertFalse(destination.exists())
                    self.assertEqual(list((source / ".state").iterdir()), [])
                finally:
                    if destination.exists():
                        shutil.rmtree(destination)


if __name__ == "__main__":
    unittest.main()
