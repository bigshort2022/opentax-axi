"""Dated public capability evidence, not live discovery or personal filing status.

report() performs no I/O. The selected executable fingerprint identifies only the
local observations; the upstream source revision is not its proven build source.
"""

_DATE = "2026-10-16"
_REVISION = "336fa2d902409c70bdba2aff53518175f0d602e7"
_SOURCE = f"https://github.com/filedcom/opentax/blob/{_REVISION}"
_ENGINE_ID = "opentax-2.0.14-observed"
_SHA256 = "a3527d0006de22022efee076611c756923bdbffc772cb4f6fb7fdfddee66e5f2"
_EVIDENCE_DOC = "docs/evaluations/2026-10-16-capabilities.md"


def report():
    """Return a fresh JSON-safe snapshot for TY2022–2025 federal and CA.

    Each operation explicitly binds its year/jurisdiction and engine reference.
    That reference resolves the selected executable's observed version/hash; it
    does not certify advertised upstream behavior on that executable. Unknown is
    an evidence gap, not a finding that a person cannot prepare or file a return.
    """
    evidence = [
        {
            "id": "local-identity",
            "date": _DATE,
            "engine_ref": _ENGINE_ID,
            "tax_year": None,
            "jurisdiction": None,
            "operation": "identity",
            "verification_level": "observed",
            "sources": [f"{_EVIDENCE_DOC}#local-observations"],
            "summary": "Selected executable bytes hashed; version command reported opentax 2.0.14.",
            "limitations": "Historical observation only; no runtime executable selection or recheck.",
        },
        {
            "id": "local-help",
            "date": _DATE,
            "engine_ref": _ENGINE_ID,
            "tax_year": None,
            "jurisdiction": None,
            "operation": "help",
            "verification_level": "observed",
            "sources": [f"{_EVIDENCE_DOC}#local-observations"],
            "summary": (
                "Help lists computed return reads, MeF business-rule validation, "
                "PDF/MeF exports and draft options. Only help was run."
            ),
            "limitations": "Command presence does not establish year/state or successful operation.",
        },
        {
            "id": "local-nodes",
            "date": _DATE,
            "engine_ref": _ENGINE_ID,
            "tax_year": None,
            "jurisdiction": None,
            "operation": "node_registration",
            "verification_level": "registered",
            "sources": [f"{_EVIDENCE_DOC}#local-observations"],
            "summary": (
                "node list reported 223 registered nodes including f1040; node inspect "
                "reported f1040 implemented with an input schema and no output nodes."
            ),
            "limitations": (
                "Unscoped node registration/schema only, not a year/state coverage test. "
                "No calculations, validation or exports were exercised."
            ),
        },
        {
            "id": "upstream-readme",
            "date": _DATE,
            "engine_ref": None,
            "source_revision": _REVISION,
            "tax_year": 2025,
            "jurisdiction": "federal",
            "operation": "documented_workflow",
            "verification_level": "advertised",
            "sources": [
                f"{_SOURCE}/README.md#calculation-review-export-and-filing-are-different-stages"
            ],
            "summary": (
                "README advertises federal Form 1040 TY2025, partial calculations, "
                "implemented MeF business-rule checks and PDF/MeF export. It disclaims "
                "complete situation/year/state coverage; CLI export does not perform XSD "
                "validation and is neither transmission nor acceptance."
            ),
            "limitations": (
                "Upstream documentation, not independently verified tax coverage or official "
                "validation. Relationship of this source revision to selected binary not established."
            ),
        },
        {
            "id": "source-catalog",
            "date": _DATE,
            "engine_ref": None,
            "source_revision": _REVISION,
            "tax_year": 2025,
            "jurisdiction": "federal",
            "operation": "source_registration",
            "verification_level": "registered",
            "sources": [f"{_SOURCE}/catalog.ts"],
            "summary": (
                "Inspected source catalog registers f1040:2025; no TY2022–2024 federal "
                "or CA catalog entry was present in this source snapshot."
            ),
            "limitations": (
                "Source registration is not end-to-end support. Relationship of this source "
                "revision to selected binary not established; absence is not proof about "
                "all releases, external tools or possible preparation routes."
            ),
        },
    ]
    operation_checks = {
        "calculate": "independent year-specific calculations and diagnostic/form coverage",
        "validate": "implemented business rules separately from applicable official schema checks",
        "export_pdf": "year-correct rendering and every page against reconciled source workpapers",
        "export_mef": (
            "year-specific XML/schema coverage and a separately authorized downstream filing route"
        ),
    }
    rows = []
    for year in range(2022, 2026):
        for jurisdiction in ("federal", "CA"):
            advertised = (year, jurisdiction) == (2025, "federal")
            route = (
                f"Verify {year} {jurisdiction} coverage using year/jurisdiction-specific forms "
                "and instructions; choose another preparation tool with verified matching "
                "coverage or a qualified preparer if this engine remains unverified."
            )
            reason = (
                "Federal TY2025 workflow is advertised and source-registered, not verified "
                "end-to-end on the observed executable."
                if advertised
                else "The inspected source catalog does not establish this year/jurisdiction's "
                "coverage; local node names and federal TY2025 claims do not establish it either."
            )
            operations = []
            for operation, check in operation_checks.items():
                operations.append(
                    {
                        "operation": operation,
                        "engine_ref": _ENGINE_ID,
                        "tax_year": year,
                        "jurisdiction": jurisdiction,
                        "coverage": "unverified",
                        "verification_level": "advertised" if advertised else "unknown",
                        "evidence_refs": ["local-identity", "source-catalog"]
                        + (["upstream-readme", "local-help"] if advertised else []),
                        "limitation": (
                            "Advertised in upstream documentation; not exercised on the selected "
                            "executable. Source-to-binary build provenance is not established."
                            if advertised
                            else "Inspected evidence does not establish this operation for this "
                            "year/jurisdiction; do not substitute federal/current-year coverage."
                        ),
                        "next_action": f"{route} Specifically verify {check}.",
                    }
                )
            rows.append(
                {
                    "key": f"{year}:{jurisdiction}",
                    "tax_year": year,
                    "jurisdiction": jurisdiction,
                    "coverage": "unverified",
                    "decision": "alternative_route_needed",
                    "reason": reason,
                    "next_action": route,
                    "operations": operations,
                }
            )
    return {
        "schema": "capability-report/1",
        "as_of": _DATE,
        "runtime_probed": False,
        "engine": {
            "id": _ENGINE_ID,
            "name": "OpenTax",
            "version": "2.0.14",
            "sha256": _SHA256,
            "observed_on": _DATE,
            "evidence_refs": ["local-identity", "local-help", "local-nodes"],
        },
        "verification_levels": {
            "unknown": "No sufficient scoped evidence; verify or use an alternative preparation route.",
            "advertised": "Upstream claim only, not independently exercised.",
            "registered": "Node/schema or source catalog entry only, not operational tax coverage.",
            "observed": "Named read-only command output observed, not tax correctness.",
            "verified": "Scoped end-to-end operation independently checked; no such claim here.",
        },
        "evidence": evidence,
        "rows": rows,
        "limitations": (
            "Dated public snapshot, not live discovery, personal filing status or a readiness score. "
            "Research may be stale. No calculations, return reads, validation, exports, mutations, "
            "submission or payment were performed. No official-source validation, legal approval, "
            "filing readiness or acceptance is established; no private returns are assumed to exist."
        ),
    }
