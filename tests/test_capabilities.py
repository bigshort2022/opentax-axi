"""Public, generic capability evidence; no return fixtures or executable calls."""

import importlib
import importlib.util
import json
import re
import unittest
from unittest.mock import patch


class CapabilityReportTests(unittest.TestCase):
    def report(self):
        self.assertIsNotNone(
            importlib.util.find_spec("opentax_axi.capabilities"),
            "the capability report module must exist",
        )
        return importlib.import_module("opentax_axi.capabilities").report()

    def test_all_eight_year_jurisdiction_pairs_are_explicit_and_unverified(self):
        report = self.report()
        self.assertEqual(report["schema"], "capability-report/1")
        rows = report["rows"]
        self.assertEqual(len(rows), 8)
        self.assertEqual(
            [(row["tax_year"], row["jurisdiction"]) for row in rows],
            [
                (year, jurisdiction)
                for year in range(2022, 2026)
                for jurisdiction in ("federal", "CA")
            ],
        )
        for row in rows:
            self.assertEqual(row["coverage"], "unverified")
            self.assertEqual(row["decision"], "alternative_route_needed")
            self.assertTrue(row["reason"])
            self.assertTrue(row["next_action"])

    def test_observed_executable_identity_is_not_a_runtime_probe(self):
        report = self.report()
        engine = report["engine"]
        self.assertEqual(engine["version"], "2.0.14")
        self.assertEqual(
            engine["sha256"], "a3527d0006de22022efee076611c756923bdbffc772cb4f6fb7fdfddee66e5f2"
        )
        self.assertEqual(engine["observed_on"], "2026-10-16")
        self.assertFalse(report["runtime_probed"])
        self.assertIn("snapshot", report["limitations"].lower())
        self.assertIn("acceptance", report["limitations"].lower())

    def test_every_operation_binds_scope_engine_and_resolvable_evidence(self):
        report = self.report()
        evidence = {item["id"]: item for item in report["evidence"]}
        self.assertEqual(len(evidence), len(report["evidence"]))
        for row in report["rows"]:
            self.assertEqual(
                {item["operation"] for item in row["operations"]},
                {"calculate", "validate", "export_pdf", "export_mef"},
            )
            for item in row["operations"]:
                self.assertEqual(item["tax_year"], row["tax_year"])
                self.assertEqual(item["jurisdiction"], row["jurisdiction"])
                self.assertEqual(item["engine_ref"], report["engine"]["id"])
                self.assertEqual(item["coverage"], "unverified")
                self.assertTrue(item["limitation"])
                self.assertTrue(item["next_action"])
                self.assertTrue(item["evidence_refs"])
                for ref in item["evidence_refs"]:
                    self.assertIn(ref, evidence)

    def test_federal_2025_advertising_is_not_end_to_end_verification(self):
        row = self.report()["rows"][-2]
        for item in row["operations"]:
            self.assertEqual(item["verification_level"], "advertised")
            self.assertIn("upstream-readme", item["evidence_refs"])
            self.assertIn("not exercised", item["limitation"])

    def test_no_federal_or_current_year_support_is_inferred_for_other_rows(self):
        for row in self.report()["rows"]:
            if (row["tax_year"], row["jurisdiction"]) == (2025, "federal"):
                continue
            for item in row["operations"]:
                self.assertEqual(item["verification_level"], "unknown")
                self.assertIn("source-catalog", item["evidence_refs"])
                self.assertIn("not establish", item["limitation"])

    def test_unknown_routes_are_specific_to_year_and_jurisdiction(self):
        for row in self.report()["rows"]:
            for action in [row["next_action"], *(x["next_action"] for x in row["operations"])]:
                self.assertIn(str(row["tax_year"]), action)
                self.assertIn(row["jurisdiction"], action)
                self.assertIn("preparer", action)
                self.assertIn("verify", action.lower())
        self.assertNotIn("cannot file", json.dumps(self.report()).lower())

    def test_levels_explain_distinct_evidence_not_a_readiness_score(self):
        report = self.report()
        self.assertEqual(
            set(report["verification_levels"]),
            {"unknown", "advertised", "registered", "observed", "verified"},
        )
        levels = {item["verification_level"] for item in report["evidence"]}
        self.assertEqual(levels, {"advertised", "registered", "observed"})
        self.assertIn("end-to-end", report["verification_levels"]["verified"])
        registration = next(x for x in report["evidence"] if x["id"] == "local-nodes")
        self.assertIsNone(registration["tax_year"])
        self.assertIsNone(registration["jurisdiction"])
        self.assertIn("223", registration["summary"])
        self.assertIn("f1040", registration["summary"])

    def test_sources_are_dated_bounded_and_source_revision_is_not_binary_provenance(self):
        report = self.report()
        self.assertLessEqual(len(report["evidence"]), 8)
        for item in report["evidence"]:
            self.assertRegex(item["date"], r"^\d{4}-\d{2}-\d{2}$")
            self.assertTrue(item["sources"])
            self.assertTrue(item["limitations"])
            self.assertLess(len(item["summary"]), 1500)
        source = next(x for x in report["evidence"] if x["id"] == "source-catalog")
        self.assertEqual(source["source_revision"], "336fa2d902409c70bdba2aff53518175f0d602e7")
        self.assertIsNone(source["engine_ref"])
        self.assertIn("not established", source["limitations"])
        self.assertTrue(any("336fa2d" in url for url in source["sources"]))

    def test_report_is_json_safe_deterministic_and_independent_between_calls(self):
        first = self.report()
        baseline = json.dumps(first, sort_keys=True, allow_nan=False)
        self.assertEqual(baseline, json.dumps(self.report(), sort_keys=True, allow_nan=False))
        first["rows"][0]["operations"][0]["evidence_refs"].clear()
        first["evidence"][0]["sources"].clear()
        first["verification_levels"].clear()
        self.assertEqual(baseline, json.dumps(self.report(), sort_keys=True, allow_nan=False))

    def test_report_does_not_read_files_or_execute_commands(self):
        # Load the module before blocking I/O; importing Python itself may read files.
        self.report()
        with (
            patch("builtins.open", side_effect=AssertionError("no file reads")),
            patch("subprocess.Popen", side_effect=AssertionError("no executable calls")),
        ):
            self.assertEqual(len(self.report()["rows"]), 8)

    def test_public_output_contains_no_local_executable_paths_or_raw_schema(self):
        text = json.dumps(self.report(), allow_nan=False)
        self.assertLess(len(text), 65000)
        for forbidden in ("/Users/", "/home/", ".state/", "bank_account_number", "ssn"):
            self.assertNotIn(forbidden, text)
        self.assertIsNone(re.search(r'"(?:returnId|return_ref|filing_state)"', text))


if __name__ == "__main__":
    unittest.main()
