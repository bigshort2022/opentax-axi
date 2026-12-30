"""Full-object prepared updates with exact whole-return verification."""

import copy
import re
import uuid
from pathlib import Path

from .client import Client
from .contracts import (
    SUPPORTED_VERSIONS,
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
from .reporting import UNRESOLVED, public_receipt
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


def ledger_path(workspace):
    return workspace / ".state" / ".opentax-axi" / "consumed"


def is_settled(record):
    """Whether one ledger record establishes its outcome; unreadable means it does not."""
    try:
        value = parse_json(regular_bytes(record, private=True).decode("utf-8"))
        return public_receipt(value, record.stem)["status"] not in UNRESOLVED
    except (GuardError, OSError, UnicodeError):
        return False


def require_settled(workspace):
    ledger = ledger_path(workspace)
    if not ledger.exists() and not ledger.is_symlink():
        return
    for record in sorted(private_directory(ledger).iterdir()):
        # Hidden names are replace_json's temporaries; the record they replace remains.
        if not record.name.startswith(".") and not is_settled(record):
            digest = record.stem if re.fullmatch("[a-f0-9]{64}", record.stem) else None
            raise GuardError("UNRESOLVED_APPLY", plan_sha256=digest)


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
    with workspace_lock(workspace) as lock:
        require_settled(workspace)
        directory = private_directory(artifacts, create=True)
        before_raw = regular_bytes(path).decode("utf-8")
        before = parse_json(before_raw)
        forms_from_state(before)  # Validate storage shape before accessing metadata.
        if before["meta"].get("returnId") != rid:
            raise GuardError("WRONG_RETURN_CONTEXT")
        client = client_factory(binary, workspace, directory / "prepare-commands", lock)
        version = client.version()
        if version not in SUPPORTED_VERSIONS:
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


def approved_plan(plan_file, approval):
    """The private artifact directory and content of the exact approved plan."""
    plan_file = Path(plan_file).absolute()
    reject_code_location(plan_file.parent, "ARTIFACTS_IN_CODE_TREE")
    directory = private_directory(plan_file.parent)
    raw = regular_bytes(plan_file, private=True)
    if sha256(raw) != approval:
        raise GuardError("APPROVAL_MISMATCH")
    return directory, parse_json(raw.decode("utf-8"))


def bound_binary(plan, workspace):
    binary, fingerprint = binary_identity(plan["binary"])
    if (
        str(workspace) != plan["workspace"]
        or binary != plan["binary"]
        or fingerprint != plan["binary_sha256"]
    ):
        raise GuardError("CONTEXT_OR_EXECUTABLE_CHANGED")
    return binary


def restore_original(client, plan, path, before, original):
    """Write the complete original entry once and verify the entire original return."""
    client.update(plan["return_id"], plan["entry_id"], original)
    if not equal(parse_json(regular_bytes(path).decode("utf-8")), before):
        raise GuardError("ROLLBACK_STATE_MISMATCH")
    checked_forms(client, plan["return_id"], before)
    if not equal(parse_json(regular_bytes(path).decode("utf-8")), before):
        raise GuardError("ROLLBACK_STATE_CHANGED")


def apply_plan(plan_file, approval, *, client_factory=Client):
    directory, plan = approved_plan(plan_file, approval)
    before, expected, original = validate_plan(plan)
    workspace = Path(plan["workspace"]).resolve(strict=True)
    binary = bound_binary(plan, workspace)
    path = state_path(workspace, plan["return_id"])
    reject_code_location(path, "WORKSPACE_IN_CODE_TREE")
    receipt_path = directory / "receipt.json"
    with workspace_lock(workspace) as lock:
        require_settled(workspace)
        if receipt_path.exists() or receipt_path.is_symlink():
            raise GuardError("PLAN_ALREADY_CONSUMED")
        ledger = ledger_path(workspace)
        private_directory(ledger.parent, create=not ledger.parent.exists())
        private_directory(ledger, create=not ledger.exists())
        consumed_path = ledger / (approval + ".json")
        if consumed_path.exists() or consumed_path.is_symlink():
            raise GuardError("PLAN_ALREADY_CONSUMED")
        if sha256(regular_bytes(path)) != plan["before_sha256"]:
            raise GuardError("STALE_PLAN")
        client = client_factory(binary, workspace, directory / "apply-commands", lock)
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
                    if not equal(parse_json(regular_bytes(path).decode("utf-8")), before):
                        raise GuardError("STATE_CHANGED_DURING_READBACK")
                    receipt.update(status="failed_unchanged", rollback_verified=True)
                elif same_non_target(before, current, plan["node_type"], plan["entry_id"]):
                    restore_original(client, plan, path, before, original)
                    receipt.update(status="failed_rolled_back", rollback_verified=True)
            except (GuardError, OSError, UnicodeError):
                receipt["status"] = "recovery_required"
        replace_json(receipt_path, receipt)
        replace_json(consumed_path, receipt)
        return receipt


def keep_replaced_state(directory, raw):
    """Private copy of a state about to be overwritten; it may hold a later edit."""
    kept = directory / ("replaced-" + sha256(raw) + ".return.json")
    if kept.exists():
        if regular_bytes(kept, private=True) == raw:
            return
        kept.unlink()  # Cut short by an interrupted recovery.
    write_exclusive(kept, raw)


def recover(plan_file, approval, *, restore=None, accept_current=None, client_factory=Client):
    """Settle one unresolved apply from the stored state, never from its own receipt.

    Both options are the SHA-256 of state bytes the owner reviewed. `restore` approves
    replacing them with the original entry; `accept_current` keeps them unverified.
    """
    directory, plan = approved_plan(plan_file, approval)
    workspace = Path(plan["workspace"]).resolve(strict=True)
    path = state_path(workspace, plan["return_id"])
    reject_code_location(path, "WORKSPACE_IN_CODE_TREE")
    with workspace_lock(workspace) as lock:
        record = ledger_path(workspace) / (approval + ".json")
        if not record.exists() and not record.is_symlink():
            raise GuardError("PLAN_NOT_CONSUMED")
        if is_settled(record):
            raise GuardError("ALREADY_SETTLED")
        receipt = {
            "plan_sha256": approval,
            "changed_fields": sorted(plan["patch"]),
            "verified": False,
            "rollback_verified": False,
            "recovered": True,
        }
        if accept_current is not None:
            if sha256(regular_bytes(path)) != accept_current:
                raise GuardError("STATE_NOT_REVIEWED")
            receipt["status"] = "accepted_unverified"
        else:
            before, expected, original = validate_plan(plan)
            binary = bound_binary(plan, workspace)
            client = client_factory(binary, workspace, directory / "recover-commands", lock)
            if client.version() != plan["version"]:
                raise GuardError("VERSION_CHANGED")
            raw = regular_bytes(path)
            current = parse_json(raw.decode("utf-8"))
            if equal(current, expected):
                checked_forms(client, plan["return_id"], expected)
                status = "noop_verified" if equal(before, expected) else "applied_verified"
                receipt.update(status=status, verified=True)
            elif equal(current, before):
                checked_forms(client, plan["return_id"], before)
                receipt.update(status="failed_unchanged", rollback_verified=True)
            elif not same_non_target(before, current, plan["node_type"], plan["entry_id"]):
                raise GuardError("UNRELATED_DRIFT")
            elif restore is None:
                raise GuardError("RESTORE_NOT_APPROVED")
            elif sha256(raw) != restore:
                raise GuardError("STATE_NOT_REVIEWED")
            else:
                keep_replaced_state(directory, raw)
                if regular_bytes(path) != raw:
                    raise GuardError("STATE_NOT_REVIEWED")
                restore_original(client, plan, path, before, original)
                receipt.update(status="failed_rolled_back", rollback_verified=True)
            settled = expected if receipt["verified"] else before
            if not equal(parse_json(regular_bytes(path).decode("utf-8")), settled):
                raise GuardError("STATE_CHANGED_DURING_READBACK")
        # The ledger is last: until it is replaced, the workspace stays refused.
        replace_json(directory / "receipt.json", receipt)
        replace_json(record, receipt)
        return receipt
