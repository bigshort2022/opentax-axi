"""Full-object prepared updates with exact whole-return verification."""

import copy
import uuid
from pathlib import Path

from .client import Client
from .contracts import (
    SUPPORTED_VERSION,
    GuardError,
    candidate_fields,
    equal,
    forms_from_state,
    identifier,
    normalized_forms,
    parse_json,
    sha256,
    validate_plan,
)
from .storage import (
    binary_identity,
    private_directory,
    regular_bytes,
    reject_code_location,
    replace_json,
    state_path,
    workspace_lock,
    write_exclusive,
    write_json,
)


def checked_forms(client, rid, state):
    observed = normalized_forms(client.forms(rid))
    if not equal(observed, normalized_forms(forms_from_state(state))):
        raise GuardError("CLI_STORE_DISAGREEMENT")
    return observed


def prepare(
    workspace, binary, return_id, entry_id, patch_file, artifacts, *, client_factory=Client
):
    rid, eid = identifier(return_id, True), identifier(entry_id)
    workspace = Path(workspace).resolve(strict=True)
    path = state_path(workspace, rid)
    reject_code_location(path, "WORKSPACE_IN_CODE_TREE")
    binary, fingerprint = binary_identity(binary)
    patch = parse_json(regular_bytes(patch_file, private=True, limit=1024 * 1024).decode("utf-8"))
    reject_code_location(artifacts, "ARTIFACTS_IN_CODE_TREE")
    directory = private_directory(artifacts, create=True)
    with workspace_lock(workspace):
        before_raw = regular_bytes(path).decode("utf-8")
        before = parse_json(before_raw)
        forms_from_state(before)  # Validate storage shape before accessing metadata.
        if before["meta"].get("returnId") != rid:
            raise GuardError("WRONG_RETURN_CONTEXT")
        client = client_factory(binary, workspace, directory / "prepare-commands")
        version = client.version()
        if version != SUPPORTED_VERSION:
            raise GuardError("UNSUPPORTED_VERSION")
        forms = checked_forms(client, rid, before)
        entries = [f for f in forms if f["id"] == eid]
        if len(entries) != 1:
            raise GuardError("ENTRY_NOT_FOUND")
        entry = entries[0]
        schema = client.inspect(entry["nodeType"])
        if (
            not isinstance(schema, dict)
            or schema.get("nodeType") != entry["nodeType"]
            or schema.get("implemented") is not True
            or not isinstance(schema.get("schema"), list)
        ):
            raise GuardError("UNSUPPORTED_SCHEMA")
        write_json(directory / "observed-schema.json", schema)
        candidate = candidate_fields(entry["fields"], patch)
        if regular_bytes(path).decode("utf-8") != before_raw:
            raise GuardError("STATE_CHANGED_DURING_PREPARE")
        plan = {
            "format": "opentax-guard/1",
            "plan_id": uuid.uuid4().hex,
            "workspace": str(workspace),
            "binary": binary,
            "binary_sha256": fingerprint,
            "version": version,
            "return_id": rid,
            "entry_id": eid,
            "before_raw": before_raw,
            "before_sha256": sha256(before_raw.encode()),
            "forms_before": forms,
            "node_type": entry["nodeType"],
            "patch": patch,
            "candidate": candidate,
        }
        validate_plan(plan)
        write_exclusive(directory / "before.return.json", before_raw.encode())
        write_json(directory / "plan.json", plan)
        digest = sha256(regular_bytes(directory / "plan.json", private=True))
    return {
        "status": "prepared",
        "plan": str(directory / "plan.json"),
        "plan_sha256": digest,
        "changed_fields": sorted(k for k in patch if not equal(entry["fields"][k], candidate[k])),
    }


def same_non_target(before, current, node, eid):
    def masked(state):
        value = copy.deepcopy(state)
        entries = value["inputs"][node]
        match = [e for e in entries if e["id"] == eid]
        if len(match) != 1:
            raise GuardError("AMBIGUOUS_RECOVERY")
        match[0]["fields"] = {}
        return value

    try:
        return equal(masked(before), masked(current))
    except (KeyError, TypeError, GuardError):
        return False


def apply_plan(plan_file, approval, *, client_factory=Client):
    plan_file = Path(plan_file).absolute()
    reject_code_location(plan_file.parent, "ARTIFACTS_IN_CODE_TREE")
    directory = private_directory(plan_file.parent)
    raw = regular_bytes(plan_file, private=True)
    if sha256(raw) != approval:
        raise GuardError("APPROVAL_MISMATCH")
    plan = parse_json(raw.decode("utf-8"))
    before, expected, original = validate_plan(plan)
    workspace = Path(plan["workspace"]).resolve(strict=True)
    binary, fingerprint = binary_identity(plan["binary"])
    if (
        str(workspace) != plan["workspace"]
        or binary != plan["binary"]
        or fingerprint != plan["binary_sha256"]
    ):
        raise GuardError("CONTEXT_OR_EXECUTABLE_CHANGED")
    path = state_path(workspace, plan["return_id"])
    reject_code_location(path, "WORKSPACE_IN_CODE_TREE")
    receipt_path = directory / "receipt.json"
    with workspace_lock(workspace):
        if receipt_path.exists() or receipt_path.is_symlink():
            raise GuardError("PLAN_ALREADY_CONSUMED")
        ledger_root = workspace / ".state" / ".opentax-axi"
        private_directory(ledger_root, create=not ledger_root.exists())
        ledger = private_directory(
            ledger_root / "consumed", create=not (ledger_root / "consumed").exists()
        )
        consumed_path = ledger / (approval + ".json")
        if consumed_path.exists() or consumed_path.is_symlink():
            raise GuardError("PLAN_ALREADY_CONSUMED")
        if sha256(regular_bytes(path)) != plan["before_sha256"]:
            raise GuardError("STALE_PLAN")
        client = client_factory(binary, workspace, directory / "apply-commands")
        if client.version() != plan["version"]:
            raise GuardError("VERSION_CHANGED")
        checked_forms(client, plan["return_id"], before)
        if sha256(regular_bytes(path)) != plan["before_sha256"]:
            raise GuardError("STALE_PLAN")
        receipt = {
            "status": "in_progress",
            "plan_sha256": approval,
            "changed_fields": sorted(plan["patch"]),
            "verified": False,
            "rollback_verified": False,
        }
        # Workspace-global reservation prevents replay after copying/moving artifact directories.
        write_json(consumed_path, receipt)
        write_json(receipt_path, receipt)
        try:
            if equal(before, expected):
                receipt.update(status="noop_verified", verified=True)
            else:
                client.update(plan["return_id"], plan["entry_id"], plan["candidate"])
                current = parse_json(regular_bytes(path).decode("utf-8"))
                if not equal(current, expected):
                    raise GuardError("STATE_VERIFICATION_FAILED")
                checked_forms(client, plan["return_id"], expected)
                # Reads must not have changed the file, and drift during readback is not success.
                if not equal(parse_json(regular_bytes(path).decode("utf-8")), expected):
                    raise GuardError("STATE_CHANGED_DURING_READBACK")
                receipt.update(status="applied_verified", verified=True)
        except (GuardError, OSError, UnicodeError) as exc:
            receipt["error"] = exc.code if isinstance(exc, GuardError) else "LOCAL_IO_FAILED"
            receipt["recovery_allowed"] = (
                exc.recovery_allowed if isinstance(exc, GuardError) else True
            )
            receipt["status"] = "recovery_required"
            try:
                if not receipt["recovery_allowed"]:
                    # A possibly surviving writer must not race automatic recovery.
                    raise GuardError("CLI_CLEANUP_UNCERTAIN")
                current = parse_json(regular_bytes(path).decode("utf-8"))
                if equal(current, before):
                    checked_forms(client, plan["return_id"], before)
                    receipt.update(status="failed_unchanged", rollback_verified=True)
                elif same_non_target(before, current, plan["node_type"], plan["entry_id"]):
                    client.update(plan["return_id"], plan["entry_id"], original)
                    if not equal(parse_json(regular_bytes(path).decode("utf-8")), before):
                        raise GuardError("ROLLBACK_STATE_MISMATCH")
                    checked_forms(client, plan["return_id"], before)
                    if not equal(parse_json(regular_bytes(path).decode("utf-8")), before):
                        raise GuardError("ROLLBACK_STATE_CHANGED")
                    receipt.update(status="failed_rolled_back", rollback_verified=True)
            except (GuardError, OSError, UnicodeError):
                receipt["status"] = "recovery_required"
        replace_json(receipt_path, receipt)
        replace_json(consumed_path, receipt)
        return receipt
