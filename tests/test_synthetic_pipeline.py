"""Orchestration against a local store fixture; never the upstream executable."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import uuid
from pathlib import Path

from opentax_axi.contracts import GuardError, canonical, forms_from_state, parse_json
from opentax_axi.synthetic import corrected_entries, generate
from opentax_axi.synthetic_pipeline import STAGES, run

CHECKOUT = Path(__file__).resolve().parents[1]


class FakeUpstream:
    """Public orchestration fixture, not a live-behavior substitute."""

    updates = 0
    rejected = 2

    def __init__(self, binary, workspace, logs, writer_lock=None):
        self.returns = Path(workspace) / ".state/returns"

    def _path(self, rid):
        return self.returns / rid / "return.json"

    def _load(self, rid):
        return parse_json(self._path(rid).read_text())

    def version(self):
        return "2.7.0"

    def create_return(self, year):
        rid = str(uuid.uuid4())
        (self.returns / rid).mkdir(mode=0o700)
        self._path(rid).write_text(
            canonical({"meta": {"returnId": rid, "year": year}, "inputs": {}})
        )
        return rid

    def add(self, rid, node, fields):
        state = self._load(rid)
        entries = state["inputs"].setdefault(node, [])
        entries.append({"id": f"{node}_{len(entries) + 1:02d}", "fields": fields})
        self._path(rid).write_text(canonical(state))
        return entries[-1]["id"]

    def forms(self, rid):
        return forms_from_state(self._load(rid))

    def inspect(self, node):
        return {"nodeType": node, "implemented": True, "schema": [], "outputNodes": []}

    def update(self, rid, eid, fields):
        type(self).updates += 1
        state = self._load(rid)
        for entries in state["inputs"].values():
            for entry in entries:
                if entry["id"] == eid:
                    entry["fields"] = fields
        self._path(rid).write_text(canonical(state))

    def computed(self, rid):
        return {"complete": True, "failedNodes": [], "summary": {}}

    def validation(self, rid):
        return {"summary": {"rejected": self.rejected}, "canFile": False, "entries": []}

    def export_mef(self, rid, output):
        Path(output).write_bytes(b"<Return/>\n")


class PipelineTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.binary = self.root / "tool"
        shutil.copyfile("/usr/bin/true", self.binary)
        self.binary.chmod(0o700)
        self.output = self.root / "run"
        FakeUpstream.updates = 0

    def stored(self, result):
        path = self.output / "workspace/.state/returns" / result["return_id"] / "return.json"
        state = json.loads(path.read_text())
        return {e["id"]: e["fields"] for entries in state["inputs"].values() for e in entries}

    def matrix_row(self, result, key="2025:federal"):
        matrix = json.loads(
            (self.output / "households" / result["id"] / "filing-matrix.json").read_text()
        )
        return next(
            row for row in matrix["rows"] if f"{row['tax_year']}:{row['jurisdiction']}" == key
        )

    def test_verified_run_completes_every_stage_and_leaves_the_corrected_store(self):
        report = run(self.output, self.binary, client_factory=FakeUpstream)
        self.assertEqual(report["status"], "synthetic_run_verified")
        self.assertEqual(json.loads((self.output / "run.json").read_text()), report)
        for household, result in zip(generate()["households"], report["households"]):
            self.assertEqual(result["stages"], dict(STAGES))
            stored = self.stored(result)
            for entry in corrected_entries(household):
                self.assertEqual(stored[result["entry_ids"][entry["key"]]], entry["fields"])
            row = self.matrix_row(result)
            self.assertEqual(
                row["checks"], {"sources": "pass", "calculations": "unknown", "package": "pass"}
            )
            self.assertEqual(result["decision"], "blocked_on_evidence")
            page = (self.output / "households" / result["id"] / "filing-queue.html").read_text()
            self.assertIn("not filing authorization", page)
        # One real write per household: the repeat must be a verified no-op.
        self.assertEqual(FakeUpstream.updates, len(report["households"]))

    def test_artifacts_outside_the_upstream_store_are_owner_private(self):
        run(self.output, self.binary, client_factory=FakeUpstream)
        store = self.output / "workspace/.state/returns"
        for path in self.output.rglob("*"):
            if store not in path.parents:
                self.assertEqual(path.stat().st_mode & 0o077, 0, path.name)

    def test_seed_that_loses_a_field_stops_that_household_before_any_guarded_write(self):
        class Lossy(FakeUpstream):
            def add(self, rid, node, fields):
                kept = dict(fields)
                if node == "w2":
                    del kept["source_document_reference"]
                return super().add(rid, node, kept)

        report = run(self.output, self.binary, client_factory=Lossy)
        self.assertEqual(report["status"], "synthetic_run_incomplete")
        wage, business = report["households"]
        self.assertEqual(wage["failed_stage"], "seed")
        self.assertEqual(wage["stages"], {"seed": "SEED_VERIFICATION_FAILED"})
        self.assertEqual(self.matrix_row(wage)["checks"]["sources"], "fail")
        self.assertEqual(self.matrix_row(wage)["checks"]["package"], "unknown")
        # The other household is unaffected and still gets its one guarded write.
        self.assertIsNone(business["failed_stage"])
        self.assertEqual(Lossy.updates, 1)

    def test_guard_refusal_is_recorded_with_the_guard_code(self):
        class Unsupported(FakeUpstream):
            def version(self):
                return "2.6.0"

        report = run(self.output, self.binary, client_factory=Unsupported)
        for result in report["households"]:
            self.assertEqual(result["failed_stage"], "correction")
            self.assertEqual(result["stages"]["correction"], "UNSUPPORTED_VERSION")
        self.assertEqual(Unsupported.updates, 0)

    def test_return_without_rejects_still_needs_calculation_review(self):
        class Clean(FakeUpstream):
            rejected = 0

        report = run(self.output, self.binary, client_factory=Clean)
        self.assertEqual(
            {result["decision"] for result in report["households"]},
            {"professional_review_needed"},
        )
        self.assertEqual(
            self.matrix_row(report["households"][0], "2025:CA")["filing_state"], "not_started"
        )

    def test_output_inside_checkout_or_already_present_creates_nothing(self):
        inside = CHECKOUT / (".blocked-synthetic-" + uuid.uuid4().hex)
        with self.assertRaises(GuardError) as ctx:
            run(inside, self.binary, client_factory=FakeUpstream)
        self.assertEqual(ctx.exception.code, "ARTIFACTS_IN_CODE_TREE")
        self.assertFalse(inside.exists())
        self.output.mkdir(mode=0o700)
        with self.assertRaises(FileExistsError):
            run(self.output, self.binary, client_factory=FakeUpstream)
        self.assertEqual(list(self.output.iterdir()), [])


class PipelineCLITests(unittest.TestCase):
    script = CHECKOUT / "scripts/synthetic-pipeline"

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

    def test_context_and_every_help(self):
        result = self.run_cli()
        self.assertEqual(result.returncode, 0)
        self.assertIn("taxpayer_data: false", result.stdout)
        for command in ([], ["generate"], ["run"]):
            self.assertEqual(self.run_cli(*command, "--help").returncode, 0)

    def test_usage_errors_do_not_echo_arguments(self):
        result = self.run_cli("run", "--PRIVATE_SENTINEL")
        self.assertEqual(result.returncode, 2)
        self.assertIn("code: USAGE", result.stdout)
        self.assertNotIn("PRIVATE_SENTINEL", result.stdout + result.stderr)

    def test_generate_writes_the_reproducible_private_dataset(self):
        target = self.directory / "dataset.json"
        result = self.run_cli("generate", "--output", str(target), "--seed", "4", "--count", "2")
        self.assertEqual(result.returncode, 0)
        self.assertIn("households: 4", result.stdout)
        self.assertEqual(json.loads(target.read_text()), generate(4, 2))
        self.assertEqual(target.stat().st_mode & 0o777, 0o600)
        again = self.run_cli("generate", "--output", str(target))
        self.assertEqual(again.returncode, 1)

    def test_refused_requests_report_fixed_codes_and_create_nothing(self):
        output = self.directory / "run"
        for args, code in (
            (["generate", "--output", str(output), "--count", "0"], "synthetic_invalid_request"),
            (
                ["run", "--output", str(output), "--binary", str(self.directory / "absent")],
                "SYNTHETIC_PIPELINE_FAILED",
            ),
        ):
            with self.subTest(code=code):
                result = self.run_cli(*args)
                self.assertEqual(result.returncode, 1)
                self.assertIn(f"code: {code}\n", result.stdout)
                self.assertEqual(result.stderr, "")
                self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
