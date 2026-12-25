"""Read-only preparation views; no tax calculation or filing authorization.

Validation accepts empty/partial matrices, with at most eight distinct rows.
Bounds: 128 issues/row, 64 references/list, 512 characters/reference,
2,000 characters/reason or action, and 64 ASCII characters/issue ID.
Errors contain only fixed codes, never supplied values or source references.

Decision precedence: unknown/reported status, unclassified nonmaterial issues,
required/material issues or unresolved dependencies, review, capability, failed
checks, incomplete checks, then review candidate. Every open issue remains
visible regardless of the primary decision. Output order is year then federal/CA;
issue IDs and dependencies are sorted. Counts include zero-valued decisions.

Dependency policy is deliberately conservative: a reported filed/amended row
must have passing source AND calculation checks, no open blocking issues of any
category, and satisfied dependencies. Reporting status alone proves nothing
about basis/carryovers. An old package check is not required for that purpose.
The supplied source/calculation checks must cover the identified dependency;
this module cannot verify those checks or calculate the transferred amounts.
A review candidate is only a preparation milestone, never filing permission.
"""

import re

from .contracts import PublicCodeError

_ROW_KEYS = {
    "tax_year",
    "jurisdiction",
    "filing_state",
    "status_evidence_refs",
    "checks",
    "issues",
    "dependencies",
}
_ISSUE_KEYS = {
    "id",
    "category",
    "status",
    "classification_reviewed",
    "reason",
    "evidence_refs",
    "next_action",
}
_CHECKS = ("sources", "calculations", "package")
_STATES = ("unknown", "not_started", "in_progress", "filed", "amended")
_CATEGORIES = (
    "required_fact",
    "material_amount",
    "material_treatment",
    "capability",
    "review",
    "nonmaterial",
)
_DECISIONS = (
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
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", re.ASCII)
_ROW_KEY = re.compile(r"202[2-5]:(?:federal|CA)", re.ASCII)


def _shape(value, keys):
    return type(value) is dict and value.keys() == keys


def _enum(value, choices):
    return type(value) is str and value in choices


def _text(value, limit):
    return type(value) is str and 0 < len(value) <= limit and bool(value.strip())


def _refs(value):
    return type(value) is list and len(value) <= 64 and all(_text(ref, 512) for ref in value)


def _require(condition, code):
    if not condition:
        raise PublicCodeError(code)


def _key(row):
    return f"{row['tax_year']}:{row['jurisdiction']}"


def _dependency_order(rows):
    """Iterative dependency-first order; bounded and safe even for cycles."""
    remaining = {_key(row): set(row["dependencies"]) for row in rows}
    ordered = []
    while remaining:
        available = sorted(key for key, dependencies in remaining.items() if not dependencies)
        _require(bool(available), "dependency_cycle")
        ordered.extend(available)
        for key in available:
            del remaining[key]
        for dependencies in remaining.values():
            dependencies.difference_update(available)
    return ordered


def _validate_issue(item):
    _require(_shape(item, _ISSUE_KEYS), "invalid_issue")
    _require(type(item["id"]) is str and _ID.fullmatch(item["id"]) is not None, "invalid_issue_id")
    _require(_enum(item["category"], _CATEGORIES), "invalid_issue_category")
    _require(_enum(item["status"], ("open", "resolved", "not_applicable")), "invalid_issue_status")
    _require(type(item["classification_reviewed"]) is bool, "invalid_issue_classification")
    _require(_text(item["reason"], 2000), "invalid_issue_reason")
    _require(_refs(item["evidence_refs"]), "invalid_issue_evidence_refs")
    _require(_text(item["next_action"], 2000), "invalid_issue_next_action")
    _require(item["status"] == "open" or bool(item["evidence_refs"]), "issue_evidence_required")


def validate_matrix(matrix):
    """Return the same validated input, without mutation; raise fixed-code ValueError.

    A nonmaterial issue lacking evidence/review is valid input, but assessment
    must classify it rather than treating it as a documented residual.
    """
    _require(_shape(matrix, {"schema", "rows"}), "invalid_matrix")
    _require(_enum(matrix["schema"], ("filing-matrix/1",)), "invalid_schema")
    rows = matrix["rows"]
    _require(type(rows) is list and len(rows) <= 8, "invalid_rows")
    keys = set()
    for row in rows:
        _require(_shape(row, _ROW_KEYS), "invalid_row")
        year = row["tax_year"]
        _require(type(year) is int and 2022 <= year <= 2025, "invalid_tax_year")
        _require(_enum(row["jurisdiction"], ("federal", "CA")), "invalid_jurisdiction")
        key = _key(row)
        _require(key not in keys, "duplicate_row")
        keys.add(key)
        _require(_enum(row["filing_state"], _STATES), "invalid_filing_state")
        _require(_refs(row["status_evidence_refs"]), "invalid_status_evidence_refs")
        checks = row["checks"]
        _require(
            _shape(checks, set(_CHECKS))
            and all(_enum(value, ("unknown", "pass", "fail")) for value in checks.values()),
            "invalid_checks",
        )
        issues = row["issues"]
        _require(type(issues) is list and len(issues) <= 128, "invalid_issues")
        issue_ids = set()
        for item in issues:
            _validate_issue(item)
            _require(item["id"] not in issue_ids, "duplicate_issue_id")
            issue_ids.add(item["id"])
        dependencies = row["dependencies"]
        _require(
            type(dependencies) is list
            and len(dependencies) <= 8
            and all(type(dep) is str and _ROW_KEY.fullmatch(dep) for dep in dependencies),
            "invalid_dependencies",
        )
        _require(len(set(dependencies)) == len(dependencies), "invalid_dependencies")
    for row in rows:
        _require(all(dep in keys for dep in row["dependencies"]), "missing_dependency")
    _dependency_order(rows)
    return matrix


def _classify_issues(row):
    blocking, residual, unclassified = [], [], []
    for item in sorted(row["issues"], key=lambda item: item["id"]):
        if item["status"] != "open":
            continue
        if item["category"] == "nonmaterial":
            # Reason and next action are required by validation for every issue.
            if item["classification_reviewed"] and item["evidence_refs"]:
                residual.append(item)
                continue
            unclassified.append(item)
        blocking.append(item)
    return blocking, residual, unclassified


def _decision(row, blocking, unclassified, unresolved):
    state = row["filing_state"]
    if state == "unknown":
        return "confirm_filing_status"
    if state in ("filed", "amended"):
        return f"reported_{state}"
    if unclassified:
        return "needs_classification"
    categories = {item["category"] for item in blocking}
    if unresolved or categories.intersection(
        ("required_fact", "material_amount", "material_treatment")
    ):
        return "blocked_on_evidence"
    if "review" in categories:
        return "professional_review_needed"
    if "capability" in categories:
        return "alternative_route_needed"
    if "fail" in row["checks"].values():
        return "blocked_on_evidence"
    if "unknown" in row["checks"].values():
        return "continue_preparation"
    return "review_candidate"


def _next_actions(row, decision, unclassified, unresolved):
    actions = []
    state = row["filing_state"]
    if state == "unknown":
        actions.append("Confirm filing status before choosing original versus amended preparation.")
    elif state in ("filed", "amended"):
        actions.append(
            f"Verify reported {state} status against authoritative evidence; acceptance is not established."
        )
    for item in sorted(row["issues"], key=lambda item: item["id"]):
        if item["status"] == "open":
            actions.append(item["next_action"])
    for item in unclassified:
        actions.append(f"Review classification and evidence for issue {item['id']}.")
    for check in _CHECKS:
        if row["checks"][check] == "fail":
            actions.append(f"Resolve failed {check} check.")
        elif row["checks"][check] == "unknown":
            actions.append(f"Complete {check} check.")
    for dependency in unresolved:
        actions.append(
            f"Resolve dependency {dependency}: verify sources/calculations and close blocking "
            "issues and dependencies before relying on basis/carryovers."
        )
    open_categories = {item["category"] for item in row["issues"] if item["status"] == "open"}
    if "review" in open_categories:
        actions.append("Obtain focused professional review of the identified issues.")
    if "capability" in open_categories:
        actions.append(
            "Use an alternative verified preparation route for the identified capability gap."
        )
    if decision == "review_candidate":
        actions.append(
            "Review the exact package; obtain separate submission authorization. "
            "A review candidate is not filing approval."
        )
    return list(dict.fromkeys(actions))


def assess(matrix):
    """Return a new deterministic preparation assessment, never ready-to-file approval.

    References and supplied actions are private local data. Do not publish an
    assessment as a public log or treat the view as an authoritative input ledger.
    """
    validate_matrix(matrix)
    by_key = {_key(row): row for row in matrix["rows"]}
    assessed, dependency_checked = {}, {}
    for key in _dependency_order(matrix["rows"]):
        row = by_key[key]
        blocking, residual, unclassified = _classify_issues(row)
        unresolved = sorted(dep for dep in row["dependencies"] if not dependency_checked[dep])
        decision = _decision(row, blocking, unclassified, unresolved)
        assessed[key] = {
            "key": key,
            "tax_year": row["tax_year"],
            "jurisdiction": row["jurisdiction"],
            "filing_state": row["filing_state"],
            "decision": decision,
            "next_actions": _next_actions(row, decision, unclassified, unresolved),
            "blocking_issue_ids": [item["id"] for item in blocking],
            "residual_issue_ids": [item["id"] for item in residual],
            "dependencies": sorted(row["dependencies"]),
            "checks": dict(row["checks"]),
        }
        dependency_checked[key] = (
            decision in ("review_candidate", "reported_filed", "reported_amended")
            and row["checks"]["sources"] == row["checks"]["calculations"] == "pass"
            and not blocking
            and not unresolved
        )
    rows = sorted(assessed.values(), key=lambda row: (row["tax_year"], row["jurisdiction"] == "CA"))
    counts = dict.fromkeys(_DECISIONS, 0)
    for row in rows:
        counts[row["decision"]] += 1
    return {"schema": "filing-assessment/1", "rows": rows, "counts": counts}


def empty_matrix():
    """Return independent unknown rows for the eight candidate combinations."""
    return {
        "schema": "filing-matrix/1",
        "rows": [
            {
                "tax_year": year,
                "jurisdiction": jurisdiction,
                "filing_state": "unknown",
                "status_evidence_refs": [],
                "checks": dict.fromkeys(("sources", "calculations", "package"), "unknown"),
                "issues": [],
                "dependencies": [],
            }
            for year in range(2022, 2026)
            for jurisdiction in ("federal", "CA")
        ],
    }
