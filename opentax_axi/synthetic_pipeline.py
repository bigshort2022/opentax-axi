"""Seed a new synthetic workspace, then exercise guard, package review and the filing queue.

Raw return creation and entry addition happen only in the workspace this run creates.
Every later change goes through the guard. The run approves its own plans because the
data is synthetic; that is never a model for a real return.
"""

from pathlib import Path

from . import capabilities, filing_matrix, package_review, synthetic
from .client import Client
from .contracts import (
    GuardError,
    PublicCodeError,
    canonical,
    equal,
    identifier,
    normalized_forms,
    parse_json,
    sha256,
)
from .filing_view import render
from .guard import apply_plan, prepare
from .reporting import public_receipt
from .storage import (
    binary_identity,
    private_directory,
    reject_code_location,
    write_exclusive,
    write_json,
)

# Expected status of every stage, in order. A check passes only when its whole group did.
STAGES = (
    ("seed", "seeded_verified"),
    ("correction", "applied_verified"),
    ("repeat", "noop_verified"),
    ("compute", "computed"),
    ("validate", "validated"),
    ("export", "draft_exported"),
    ("package", "selected_bytes_and_context_match"),
)
_SOURCE_STAGES, _PACKAGE_STAGES = STAGES[:3], STAGES[5:]


class SeedClient(Client):
    """Upstream commands the guard never issues. Use only on a workspace this run created."""

    def _returns(self):
        return Path(self.workspace) / ".state" / "returns"

    def _created(self, args, writable, key, return_id=False):
        created = parse_json(self.call(args, writable=writable))
        # identifier() refuses a missing or malformed value with a fixed code.
        return identifier(created.get(key) if isinstance(created, dict) else None, return_id)

    def create_return(self, year):
        return self._created(
            ["return", "create", "--year", str(year), "--json"], [self._returns()], "returnId", True
        )

    def add(self, rid, node, fields):
        return self._created(
            ["form", "add", "--returnId", rid, "--node_type", node, canonical(fields), "--json"],
            [self._returns() / identifier(rid, True)],
            "id",
        )

    def computed(self, rid):
        return parse_json(self.call(["return", "get", "--returnId", rid, "--json"]))

    def validation(self, rid):
        return parse_json(self.call(["return", "validate", "--returnId", rid, "--format", "json"]))

    def export_mef(self, rid, output):
        # --force: synthetic identifiers always trip e-file identity rules. Draft only.
        self.call(
            ["return", "export", "--returnId", rid, "--type", "mef", "--draft", "--force"]
            + ["--output", str(output)],
            writable=[Path(output).parent],
        )


def _stages(household, directory, workspace, binary, client, client_factory, result):
    """Yield each stage name before running it, so a failure is attributed correctly."""

    def guarded(name, expected_status):
        plan = prepare(
            workspace,
            binary,
            rid,
            target,
            patch_file,
            directory / name,
            client_factory=client_factory,
        )
        receipt = public_receipt(
            apply_plan(plan["plan"], plan["plan_sha256"], client_factory=client_factory),
            plan["plan_sha256"],
        )
        if receipt["status"] != expected_status:
            raise GuardError("GUARD_OUTCOME_" + receipt["status"].upper())

    yield "seed"
    rid = client.create_return(synthetic.TAX_YEAR)
    ids = {e["key"]: client.add(rid, e["node_type"], e["fields"]) for e in household["entries"]}
    result.update(return_id=rid, entry_ids=ids)
    expected = [
        {"nodeType": e["node_type"], "id": ids[e["key"]], "fields": e["fields"]}
        for e in household["entries"]
    ]
    if not equal(normalized_forms(client.forms(rid)), normalized_forms(expected)):
        raise GuardError("SEED_VERIFICATION_FAILED")

    yield "correction"
    correction = household["correction"]
    patch_file = directory / "correction-patch.json"
    write_json(patch_file, correction["patch"])
    target = ids[correction["entry"]]
    guarded("correction", "applied_verified")

    yield "repeat"
    guarded("repeat", "noop_verified")

    yield "compute"
    computed = client.computed(rid)
    write_json(directory / "computed.json", computed)
    if (
        not isinstance(computed, dict)
        or computed.get("complete") is not True
        or computed.get("failedNodes") != []
    ):
        raise GuardError("COMPUTE_INCOMPLETE")

    yield "validate"
    validation = client.validation(rid)
    write_json(directory / "validation.json", validation)
    try:
        rejected, can_file = validation["summary"]["rejected"], validation["canFile"]
    except (KeyError, TypeError) as exc:
        raise GuardError("UNEXPECTED_VALIDATION_FORMAT") from exc
    if type(rejected) is not int or rejected < 0 or type(can_file) is not bool:
        raise GuardError("UNEXPECTED_VALIDATION_FORMAT")
    result["validation"] = {"rejected": rejected, "can_file": can_file}

    yield "export"
    package = private_directory(directory / "package", create=True)
    client.export_mef(rid, package / "return.xml")
    try:
        (package / "return.xml").chmod(0o600)  # Upstream chooses the creation mode.
    except FileNotFoundError as exc:
        raise GuardError("EXPORT_MISSING") from exc

    yield "package"
    context = {
        "return_ref": household["id"],
        "tax_year": synthetic.TAX_YEAR,
        "jurisdiction": "federal",
    }
    manifest = package_review.capture(package, ["return.xml"], context)
    if not manifest["files"][0]["size"]:
        raise GuardError("EXPORT_EMPTY")
    write_json(directory / "package-manifest.json", manifest)
    package_review.verify(package, manifest, context)


def _check(stages, group):
    for name, expected in group:
        if name not in stages:
            return "unknown"
        if stages[name] != expected:
            return "fail"
    return "pass"


def _issue(identity, category, reason, action, evidence):
    return {
        "id": identity,
        "category": category,
        "status": "open",
        "classification_reviewed": True,
        "reason": reason,
        "evidence_refs": evidence,
        "next_action": action,
    }


def build_matrix(household, result):
    """Filing matrix for one household, derived only from recorded stage outcomes."""
    evidence = ["synthetic run report, household " + household["id"]]
    coverage = {row["key"]: row for row in capabilities.report()["rows"]}
    matrix = filing_matrix.empty_matrix()
    for row in matrix["rows"]:
        if row["tax_year"] != synthetic.TAX_YEAR:
            continue
        gap = coverage[f"{row['tax_year']}:{row['jurisdiction']}"]
        row["status_evidence_refs"] = evidence
        row["issues"] = [
            _issue(
                "engine-coverage",
                "capability",
                "The dated capability report records no verified end-to-end coverage for "
                "this year and jurisdiction.",
                gap["next_action"],
                evidence,
            )
        ]
        if row["jurisdiction"] != "federal":
            row["filing_state"] = "not_started"
            continue
        row["filing_state"] = "in_progress"
        row["checks"] = {
            "sources": _check(result["stages"], _SOURCE_STAGES),
            "calculations": "unknown",
            "package": _check(result["stages"], _PACKAGE_STAGES),
        }
        row["issues"].append(
            _issue(
                "calculation-review",
                "review",
                "Upstream computed this return; nothing checked those figures independently.",
                "Compare the computed lines with an independent calculation before relying "
                "on them.",
                evidence,
            )
        )
        rejected = result.get("validation", {}).get("rejected", 0)
        if rejected:
            row["issues"].append(
                _issue(
                    "validation-rejects",
                    "required_fact",
                    f"Upstream validation reports {rejected} reject-level rule(s). Synthetic "
                    "identifiers and absent signature facts cannot satisfy e-file identity rules.",
                    "None for synthetic data: this return is never filed.",
                    evidence,
                )
            )
    return matrix


def _household(root, workspace, binary, household, client_factory):
    directory = private_directory(root / "households" / household["id"], create=True)
    result = {
        "id": household["id"],
        "archetype": household["archetype"],
        "stages": {},
        "failed_stage": None,
    }
    expected = dict(STAGES)
    stage = "seed"
    try:
        client = client_factory(binary, workspace, directory / "commands")
        steps = _stages(household, directory, workspace, binary, client, client_factory, result)
        stage = next(steps)
        # Advancing the generator runs the current stage; reaching the next yield completes it.
        for following in steps:
            result["stages"][stage] = expected[stage]
            stage = following
        result["stages"][stage] = expected[stage]
    except (GuardError, PublicCodeError) as exc:
        result["stages"][stage] = exc.code
        result["failed_stage"] = stage
    raw = (canonical(build_matrix(household, result)) + "\n").encode()
    write_exclusive(directory / "filing-matrix.json", raw)
    assessment = filing_matrix.assess(parse_json(raw.decode()))
    write_exclusive(directory / "filing-queue.html", render(assessment, sha256(raw)).encode())
    result["decision"] = next(
        row["decision"]
        for row in assessment["rows"]
        if row["key"] == f"{synthetic.TAX_YEAR}:federal"
    )
    return result


def run(output, binary, seed=0, count=1, *, client_factory=SeedClient):
    """Create `output`, run every household, write and return the private run report."""
    dataset = synthetic.generate(seed, count)
    reject_code_location(output, "ARTIFACTS_IN_CODE_TREE")
    binary, fingerprint = binary_identity(binary)
    root = private_directory(output, create=True)
    write_json(root / "dataset.json", dataset)
    workspace = private_directory(root / "workspace", create=True)
    private_directory(private_directory(workspace / ".state", create=True) / "returns", create=True)
    private_directory(root / "households", create=True)
    households = [
        _household(root, workspace, binary, household, client_factory)
        for household in dataset["households"]
    ]
    verified = all(item["failed_stage"] is None for item in households)
    report = {
        "schema": "synthetic-run/1",
        "status": "synthetic_run_verified" if verified else "synthetic_run_incomplete",
        "seed": seed,
        "tax_year": synthetic.TAX_YEAR,
        "binary_sha256": fingerprint,
        "households": households,
    }
    write_json(root / "run.json", report)
    return report
