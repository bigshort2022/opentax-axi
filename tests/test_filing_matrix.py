import copy
import importlib
import importlib.util
import unittest


def row(year=2025, jurisdiction="federal", state="in_progress"):
    return {
        "tax_year": year,
        "jurisdiction": jurisdiction,
        "filing_state": state,
        "status_evidence_refs": [],
        "checks": dict.fromkeys(("sources", "calculations", "package"), "unknown"),
        "issues": [],
        "dependencies": [],
    }


def matrix(*rows):
    return {"schema": "filing-matrix/1", "rows": list(rows)}


class EmptyMatrixTests(unittest.TestCase):
    def api(self):
        self.assertIsNotNone(
            importlib.util.find_spec("opentax_axi.filing_matrix"), "matrix module is missing"
        )
        return importlib.import_module("opentax_axi.filing_matrix")

    def test_empty_matrix_has_all_eight_unknown_rows(self):
        result = self.api().empty_matrix()
        expected = matrix(
            *(
                row(year, jurisdiction, "unknown")
                for year in range(2022, 2026)
                for jurisdiction in ("federal", "CA")
            )
        )
        self.assertEqual(result, expected)

    def test_empty_matrix_does_not_share_mutable_values(self):
        api = self.api()
        result = api.empty_matrix()
        before = copy.deepcopy(result)
        result["rows"][0]["checks"]["sources"] = "pass"
        result["rows"][0]["issues"].append({})
        self.assertEqual(result["rows"][1], before["rows"][1])
        self.assertEqual(api.empty_matrix(), before)


def issue(identifier="sample", category="required_fact", status="open"):
    return {
        "id": identifier,
        "category": category,
        "status": status,
        "classification_reviewed": False,
        "reason": "Generic fact requires confirmation.",
        "evidence_refs": [],
        "next_action": "Confirm the fact using the identified control.",
    }


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.api = importlib.import_module("opentax_axi.filing_matrix")
        self.assertTrue(callable(getattr(self.api, "validate_matrix", None)), "validator missing")

    def rejected(self, value, code):
        before = copy.deepcopy(value)
        with self.assertRaises(ValueError) as caught:
            self.api.validate_matrix(value)
        self.assertEqual(str(caught.exception), code)
        self.assertEqual(value, before)

    def test_valid_input_is_returned_without_mutation(self):
        value = self.api.empty_matrix()
        before = copy.deepcopy(value)
        self.assertIs(self.api.validate_matrix(value), value)
        self.assertEqual(value, before)

    def test_empty_and_partial_matrices_are_allowed(self):
        for value in (matrix(), matrix(row())):
            self.assertIs(self.api.validate_matrix(value), value)

    def test_exact_root_shape_and_schema(self):
        for value in (None, [], "private-sentinel", {}, {**matrix(), "extra": "private-sentinel"}):
            with self.subTest(value=value):
                self.rejected(value, "invalid_matrix")
        for schema in (None, [], 1, "filing-matrix/2"):
            self.rejected({"schema": schema, "rows": []}, "invalid_schema")

    def test_rows_are_a_bounded_list(self):
        for rows in (None, {}, (), [row()] * 9):
            self.rejected({"schema": "filing-matrix/1", "rows": rows}, "invalid_rows")

    def test_exact_row_shape(self):
        for value in (None, [], {}, {**row(), "extra": "private-sentinel"}):
            self.rejected(matrix(value), "invalid_row")
        for key in row():
            value = row()
            del value[key]
            self.rejected(matrix(value), "invalid_row")

    def test_year_is_exact_supported_integer(self):
        for year in (True, False, 2021, 2026, 2025.0, "2025", None, []):
            self.rejected(matrix(row(year=year)), "invalid_tax_year")

    def test_jurisdiction_is_exact(self):
        for jurisdiction in ("ca", "California", "state", "Federal", [], True):
            self.rejected(matrix(row(jurisdiction=jurisdiction)), "invalid_jurisdiction")

    def test_duplicate_row_key_rejected(self):
        self.rejected(matrix(row(), row()), "duplicate_row")

    def test_filing_state_is_exact(self):
        for state in (None, [], True, "accepted", "ready_to_file", "original"):
            self.rejected(matrix(row(state=state)), "invalid_filing_state")
        for state in ("unknown", "not_started", "in_progress", "filed", "amended"):
            self.api.validate_matrix(matrix(row(state=state)))

    def test_source_references_are_bounded_nonempty_strings(self):
        invalid = (None, "ref", (), [None], [1], [""], ["  "], ["x" * 513], ["x"] * 65)
        for refs in invalid:
            value = row()
            value["status_evidence_refs"] = refs
            self.rejected(matrix(value), "invalid_status_evidence_refs")

    def test_checks_have_exact_keys_and_values(self):
        for checks in (None, [], {}, {"sources": "pass"}, {**row()["checks"], "extra": "pass"}):
            value = row()
            value["checks"] = checks
            self.rejected(matrix(value), "invalid_checks")
        for check in ("sources", "calculations", "package"):
            for state in (None, [], True, "ok", "PASS"):
                value = row()
                value["checks"][check] = state
                self.rejected(matrix(value), "invalid_checks")

    def test_issue_list_and_exact_issue_shape(self):
        for issues in (None, (), {}, [issue()] * 129):
            value = row()
            value["issues"] = issues
            self.rejected(matrix(value), "invalid_issues")
        for item in (None, [], {}, {**issue(), "amount": 0}):
            value = row()
            value["issues"] = [item]
            self.rejected(matrix(value), "invalid_issue")
        for key in issue():
            item = issue()
            del item[key]
            value = row()
            value["issues"] = [item]
            self.rejected(matrix(value), "invalid_issue")

    def test_issue_fields_and_bounds(self):
        cases = {
            "id": ("invalid_issue_id", (None, [], "", "a b", "é", "x" * 65)),
            "category": ("invalid_issue_category", (None, [], "small_amount")),
            "status": ("invalid_issue_status", (None, [], "closed")),
            "classification_reviewed": ("invalid_issue_classification", (None, 0, 1, "true")),
            "reason": ("invalid_issue_reason", (None, [], "", " ", "x" * 2001)),
            "evidence_refs": (
                "invalid_issue_evidence_refs",
                (None, (), [""], ["x" * 513], ["x"] * 65),
            ),
            "next_action": ("invalid_issue_next_action", (None, [], "", " ", "x" * 2001)),
        }
        for field, (code, values) in cases.items():
            for invalid in values:
                with self.subTest(field=field, invalid=invalid):
                    item = issue()
                    item[field] = invalid
                    value = row()
                    value["issues"] = [item]
                    self.rejected(matrix(value), code)

    def test_issue_ids_are_unique_within_row_only(self):
        value = row()
        value["issues"] = [issue(), issue()]
        self.rejected(matrix(value), "duplicate_issue_id")
        other = row(2024)
        other["issues"] = [issue()]
        value["issues"] = [issue()]
        self.api.validate_matrix(matrix(value, other))

    def test_closed_issues_require_evidence(self):
        for status in ("resolved", "not_applicable"):
            value = row()
            item = issue(status=status)
            value["issues"] = [item]
            self.rejected(matrix(value), "issue_evidence_required")
            item["evidence_refs"] = ["control:generic"]
            self.api.validate_matrix(matrix(value))

    def test_open_nonmaterial_can_be_valid_but_unclassified(self):
        value = row()
        value["issues"] = [issue(category="nonmaterial")]
        self.api.validate_matrix(matrix(value))

    def test_dependency_shape_duplicates_and_missing_references(self):
        for dependencies in (
            None,
            (),
            "2024:federal",
            [None],
            ["2024:ca"],
            ["2024:federal"] * 2,
            ["x"] * 9,
        ):
            value = row()
            value["dependencies"] = dependencies
            self.rejected(matrix(value), "invalid_dependencies")
        value = row()
        value["dependencies"] = ["2024:federal"]
        self.rejected(matrix(value), "missing_dependency")
        self.api.validate_matrix(matrix(value, row(2024)))

    def test_dependency_cycles_rejected_without_recursion(self):
        value = row()
        value["dependencies"] = ["2025:federal"]
        self.rejected(matrix(value), "dependency_cycle")
        value = self.api.empty_matrix()
        keys = [f"{r['tax_year']}:{r['jurisdiction']}" for r in value["rows"]]
        for index, item in enumerate(value["rows"]):
            item["dependencies"] = [keys[(index + 1) % len(keys)]]
        self.rejected(value, "dependency_cycle")

    def test_valid_field_boundaries_and_all_categories(self):
        value = row()
        value["status_evidence_refs"] = ["s" * 512] * 64
        value["issues"] = [
            {
                **issue("x" * 61 + f"{i:03}", category),
                "reason": "r" * 2000,
                "next_action": "a" * 2000,
                "evidence_refs": ["e" * 512] * 64,
            }
            for i, category in enumerate(
                (
                    "required_fact",
                    "material_amount",
                    "material_treatment",
                    "capability",
                    "review",
                    "nonmaterial",
                )
            )
        ]
        self.api.validate_matrix(matrix(value))
        value["issues"] = [{**issue(f"issue_{i}")} for i in range(128)]
        self.api.validate_matrix(matrix(value))


def checked_row(year=2025, jurisdiction="federal", state="in_progress"):
    value = row(year, jurisdiction, state)
    value["checks"] = dict.fromkeys(value["checks"], "pass")
    return value


DECISIONS = (
    "confirm_filing_status",
    "reported_filed",
    "reported_amended",
    "needs_classification",
    "blocked_on_evidence",
    "professional_review_needed",
    "alternative_route_needed",
    "continue_preparation",
    "review_candidate",
)


class AssessmentTests(unittest.TestCase):
    def setUp(self):
        self.api = importlib.import_module("opentax_axi.filing_matrix")
        self.assertTrue(callable(getattr(self.api, "assess", None)), "assessment missing")

    def assessed(self, value):
        return self.api.assess(matrix(value))["rows"][0]

    def test_initial_unknowns_need_original_or_amended_confirmation(self):
        result = self.api.assess(self.api.empty_matrix())
        self.assertEqual(result["schema"], "filing-assessment/1")
        self.assertEqual(set(result), {"schema", "rows", "counts"})
        self.assertEqual(len(result["rows"]), 8)
        self.assertEqual(set(result["counts"]), set(DECISIONS))
        self.assertEqual(result["counts"]["confirm_filing_status"], 8)
        self.assertEqual(sum(result["counts"].values()), 8)
        for item in result["rows"]:
            self.assertEqual(item["decision"], "confirm_filing_status")
            self.assertTrue(any("original versus amended" in a for a in item["next_actions"]))

    def test_exact_row_shape_and_copied_values(self):
        value = checked_row()
        result = self.assessed(value)
        self.assertEqual(
            set(result),
            {
                "key",
                "tax_year",
                "jurisdiction",
                "filing_state",
                "decision",
                "next_actions",
                "blocking_issue_ids",
                "residual_issue_ids",
                "dependencies",
                "checks",
            },
        )
        for field in ("tax_year", "jurisdiction", "filing_state", "dependencies", "checks"):
            self.assertEqual(result[field], value[field])
        self.assertEqual(result["key"], "2025:federal")

    def test_assessment_is_deterministic_and_detached_without_input_mutation(self):
        value = matrix(checked_row(), checked_row(2024))
        value["rows"][0]["dependencies"] = ["2024:federal"]
        before = copy.deepcopy(value)
        first = self.api.assess(value)
        self.assertEqual(value, before)
        self.assertEqual(first, self.api.assess(value))
        self.assertEqual(first, self.api.assess(matrix(*reversed(value["rows"]))))
        first["rows"][0]["checks"]["sources"] = "fail"
        first["rows"][1]["dependencies"].append("2022:CA")
        first["rows"][0]["blocking_issue_ids"].append("invented")
        self.assertEqual(value, before)
        self.assertNotEqual(first, self.api.assess(value))

    def test_assessment_validates_before_deciding(self):
        with self.assertRaisesRegex(ValueError, "^invalid_matrix$"):
            self.api.assess({"private-sentinel": "not returned"})
        value = row()
        value["dependencies"] = ["2025:federal"]
        with self.assertRaisesRegex(ValueError, "^dependency_cycle$"):
            self.api.assess(matrix(value))

    def test_empty_assessment_has_zero_counts(self):
        self.assertEqual(
            self.api.assess(matrix()),
            {
                "schema": "filing-assessment/1",
                "rows": [],
                "counts": dict.fromkeys(DECISIONS, 0),
            },
        )

    def test_unknown_precedes_other_blockers_but_hides_none(self):
        value = checked_row(state="unknown")
        value["issues"] = [
            issue("material", "material_amount"),
            issue("classification", "nonmaterial"),
        ]
        result = self.assessed(value)
        self.assertEqual(result["decision"], "confirm_filing_status")
        self.assertEqual(result["blocking_issue_ids"], ["classification", "material"])
        for item in value["issues"]:
            self.assertIn(item["next_action"], result["next_actions"])

    def test_reported_status_never_establishes_acceptance_or_hides_issues(self):
        for state in ("filed", "amended"):
            value = row(state=state)
            value["status_evidence_refs"] = ["control:reported-status"]
            value["issues"] = [issue("required"), issue("review", "review")]
            result = self.assessed(value)
            self.assertEqual(result["decision"], f"reported_{state}")
            self.assertEqual(result["blocking_issue_ids"], ["required", "review"])
            self.assertTrue(any("acceptance" in a for a in result["next_actions"]))

    def test_required_and_material_issues_block_without_numeric_cutoffs(self):
        for category in ("required_fact", "material_amount", "material_treatment"):
            value = checked_row()
            value["issues"] = [
                {
                    **issue(category=category),
                    "classification_reviewed": True,
                    "evidence_refs": ["control:partial"],
                }
            ]
            result = self.assessed(value)
            self.assertEqual(result["decision"], "blocked_on_evidence")
            self.assertEqual(result["blocking_issue_ids"], ["sample"])
            self.assertEqual(result["residual_issue_ids"], [])

    def test_open_nonmaterial_requires_reviewed_classification_and_evidence(self):
        for reviewed, refs in ((False, []), (False, ["control:evidence"]), (True, [])):
            value = checked_row()
            value["issues"] = [
                {
                    **issue(category="nonmaterial"),
                    "classification_reviewed": reviewed,
                    "evidence_refs": refs,
                }
            ]
            result = self.assessed(value)
            self.assertEqual(result["decision"], "needs_classification")
            self.assertEqual(result["blocking_issue_ids"], ["sample"])
            self.assertEqual(result["residual_issue_ids"], [])
            self.assertTrue(any("classification" in a for a in result["next_actions"]))

    def test_documented_nonmaterial_residual_does_not_disappear(self):
        value = checked_row()
        value["issues"] = [
            {
                **issue(category="nonmaterial"),
                "classification_reviewed": True,
                "evidence_refs": ["control:reviewed"],
            }
        ]
        result = self.assessed(value)
        self.assertEqual(result["decision"], "review_candidate")
        self.assertEqual(result["blocking_issue_ids"], [])
        self.assertEqual(result["residual_issue_ids"], ["sample"])
        self.assertIn(value["issues"][0]["next_action"], result["next_actions"])

    def test_resolved_and_not_applicable_issues_do_not_block_or_become_residuals(self):
        value = checked_row()
        value["issues"] = [
            {**issue(status=status), "id": status, "evidence_refs": ["control:closure"]}
            for status in ("resolved", "not_applicable")
        ]
        result = self.assessed(value)
        self.assertEqual(result["decision"], "review_candidate")
        self.assertEqual(result["blocking_issue_ids"], [])
        self.assertEqual(result["residual_issue_ids"], [])

    def test_review_and_capability_have_actionable_routes(self):
        for category, decision in (
            ("review", "professional_review_needed"),
            ("capability", "alternative_route_needed"),
        ):
            value = checked_row()
            value["issues"] = [issue(category=category)]
            result = self.assessed(value)
            self.assertEqual(result["decision"], decision)
            self.assertEqual(result["blocking_issue_ids"], ["sample"])
            self.assertIn(value["issues"][0]["next_action"], result["next_actions"])

    def test_secondary_review_and_capability_routes_remain_visible(self):
        value = checked_row(state="unknown")
        value["issues"] = [
            {**issue("review", "review"), "next_action": "Reconcile control R."},
            {**issue("capability", "capability"), "next_action": "Verify method C."},
            issue("material", "material_amount"),
        ]
        result = self.assessed(value)
        self.assertEqual(result["decision"], "confirm_filing_status")
        self.assertEqual(result["blocking_issue_ids"], ["capability", "material", "review"])
        for item in value["issues"]:
            self.assertIn(item["next_action"], result["next_actions"])
        self.assertTrue(any("focused professional review" in a for a in result["next_actions"]))
        self.assertTrue(
            any("alternative verified preparation route" in a for a in result["next_actions"])
        )

    def test_primary_decision_precedence_preserves_all_blockers(self):
        value = checked_row()
        value["issues"] = [
            issue("classification", "nonmaterial"),
            issue("material", "material_treatment"),
            issue("capability", "capability"),
            issue("review", "review"),
        ]
        for expected in (
            "needs_classification",
            "blocked_on_evidence",
            "professional_review_needed",
            "alternative_route_needed",
        ):
            result = self.assessed(value)
            self.assertEqual(result["decision"], expected)
            self.assertEqual(set(result["blocking_issue_ids"]), {i["id"] for i in value["issues"]})
            remove = {
                "needs_classification": "classification",
                "blocked_on_evidence": "material",
                "professional_review_needed": "review",
                "alternative_route_needed": "capability",
            }[expected]
            value["issues"] = [i for i in value["issues"] if i["id"] != remove]

    def test_every_unknown_check_requires_more_preparation(self):
        for check in ("sources", "calculations", "package"):
            value = checked_row()
            value["checks"][check] = "unknown"
            result = self.assessed(value)
            self.assertEqual(result["decision"], "continue_preparation")
            self.assertTrue(any(check in a for a in result["next_actions"]))

    def test_every_failed_check_blocks_evidence_closure(self):
        for check in ("sources", "calculations", "package"):
            value = checked_row()
            value["checks"][check] = "fail"
            result = self.assessed(value)
            self.assertEqual(result["decision"], "blocked_on_evidence")
            self.assertTrue(any(check in a and "failed" in a for a in result["next_actions"]))

    def test_all_checks_pass_only_produces_candidate_with_separate_authorization(self):
        for state in ("not_started", "in_progress"):
            result = self.assessed(checked_row(state=state))
            self.assertEqual(result["decision"], "review_candidate")
            self.assertTrue(any("exact package" in a for a in result["next_actions"]))
            self.assertTrue(
                any("separate submission authorization" in a for a in result["next_actions"])
            )
            self.assertNotIn("ready_to_file", DECISIONS)

    def test_unrelated_prior_years_do_not_block(self):
        result = self.api.assess(matrix(row(2022, state="unknown"), checked_row()))
        self.assertEqual(result["rows"][1]["decision"], "review_candidate")

    def test_dependency_requires_review_candidate_or_supported_reported_status(self):
        target = checked_row()
        target["dependencies"] = ["2024:federal"]
        for state in ("unknown", "not_started", "in_progress", "filed", "amended"):
            dependency = row(2024, state=state)
            result = self.api.assess(matrix(target, dependency))
            self.assertEqual(result["rows"][1]["decision"], "blocked_on_evidence")
            self.assertEqual(result["rows"][1]["dependencies"], ["2024:federal"])
            self.assertTrue(any("2024:federal" in a for a in result["rows"][1]["next_actions"]))
        for state in ("in_progress", "filed", "amended"):
            dependency = checked_row(2024, state=state)
            result = self.api.assess(matrix(target, dependency))
            self.assertEqual(result["rows"][1]["decision"], "review_candidate")

    def test_reported_dependency_needs_sources_and_calculations_but_not_old_package(self):
        target = checked_row()
        target["dependencies"] = ["2024:federal"]
        for state in ("filed", "amended"):
            dependency = checked_row(2024, state=state)
            for check in ("sources", "calculations"):
                for status in ("unknown", "fail"):
                    dependency["checks"][check] = status
                    result = self.api.assess(matrix(target, dependency))
                    self.assertEqual(result["rows"][1]["decision"], "blocked_on_evidence")
                dependency["checks"][check] = "pass"
            for status in ("unknown", "fail", "pass"):
                dependency["checks"]["package"] = status
                result = self.api.assess(matrix(target, dependency))
                self.assertEqual(result["rows"][1]["decision"], "review_candidate")

    def test_reported_dependency_cannot_hide_any_open_blocking_issue(self):
        target = checked_row()
        target["dependencies"] = ["2024:federal"]
        for category in (
            "required_fact",
            "material_amount",
            "material_treatment",
            "nonmaterial",
            "review",
            "capability",
        ):
            dependency = checked_row(2024, state="filed")
            dependency["issues"] = [issue(category=category)]
            result = self.api.assess(matrix(target, dependency))
            self.assertEqual(result["rows"][1]["decision"], "blocked_on_evidence")
            self.assertEqual(result["rows"][0]["blocking_issue_ids"], ["sample"])

    def test_closed_material_issue_and_documented_residual_allow_dependency(self):
        target = checked_row()
        target["dependencies"] = ["2024:federal"]
        dependency = checked_row(2024, state="amended")
        dependency["issues"] = [
            {
                **issue("material", "material_treatment", "resolved"),
                "evidence_refs": ["control:closure"],
            },
            {
                **issue("residual", "nonmaterial"),
                "classification_reviewed": True,
                "evidence_refs": ["control:reviewed"],
            },
        ]
        result = self.api.assess(matrix(target, dependency))
        self.assertEqual(result["rows"][1]["decision"], "review_candidate")
        self.assertEqual(result["rows"][0]["residual_issue_ids"], ["residual"])

    def test_transitive_reported_dependencies_remain_unresolved(self):
        first = row(2022, state="filed")
        second = checked_row(2023, state="amended")
        second["dependencies"] = ["2022:federal"]
        target = checked_row()
        target["dependencies"] = ["2023:federal"]
        result = self.api.assess(matrix(target, second, first))
        self.assertEqual(result["rows"][-1]["decision"], "blocked_on_evidence")
        first["checks"]["sources"] = first["checks"]["calculations"] = "pass"
        result = self.api.assess(matrix(target, second, first))
        self.assertEqual(result["rows"][-1]["decision"], "review_candidate")

    def test_forward_and_cross_jurisdiction_dependencies_are_explicit_not_inferred(self):
        federal = checked_row()
        state = checked_row(jurisdiction="CA")
        state["dependencies"] = ["2025:federal"]
        result = self.api.assess(matrix(state, federal))
        self.assertTrue(all(r["decision"] == "review_candidate" for r in result["rows"]))
        federal["checks"]["sources"] = "fail"
        result = self.api.assess(matrix(state, federal))
        self.assertTrue(all(r["decision"] == "blocked_on_evidence" for r in result["rows"]))

    def test_order_of_issues_and_dependencies_does_not_change_assessment(self):
        value = checked_row()
        value["issues"] = [issue("z", "capability"), issue("a", "review")]
        value["dependencies"] = ["2024:federal", "2023:federal"]
        original = matrix(value, row(2024), row(2023))
        result = self.api.assess(original)
        value["issues"].reverse()
        value["dependencies"].reverse()
        self.assertEqual(result, self.api.assess(original))
        self.assertTrue(all(isinstance(a, str) for a in result["rows"][-1]["next_actions"]))


if __name__ == "__main__":
    unittest.main()
