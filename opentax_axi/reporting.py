"""Publication boundary: verified metadata only, never model prose or plan facts."""

import re

from .contracts import GuardError

# (requested outcome verified, original-state recovery verified)
FLAGS = {
    "applied_verified": (True, False),
    "noop_verified": (True, False),
    "failed_rolled_back": (False, True),
    "failed_unchanged": (False, True),
    "recovery_required": (False, False),
    "in_progress": (False, False),
    "accepted_unverified": (False, False),
}
# The outcome in the return state is not established; new guard work must stop.
UNRESOLVED = ("recovery_required", "in_progress")


def public_receipt(receipt, expected_hash):
    """Allowlist typed receipt fields; drop arbitrary extra content without echoing it.

    This validates a private helper receipt, not a signature or current tax correctness.
    Free-form model reports remain private workpapers; they are never inputs to output.
    """
    if not isinstance(receipt, dict):
        raise GuardError("INVALID_RECEIPT")
    status = receipt.get("status")
    digest = receipt.get("plan_sha256")
    if (
        not isinstance(status, str)
        or status not in FLAGS
        or not isinstance(digest, str)
        or re.fullmatch(r"[a-f0-9]{64}", digest) is None
        or digest != expected_hash
        or type(receipt.get("verified")) is not bool
        or type(receipt.get("rollback_verified")) is not bool
        or (receipt["verified"], receipt["rollback_verified"]) != FLAGS[status]
    ):
        raise GuardError("INVALID_RECEIPT")
    return {
        "status": status,
        "verified": receipt["verified"],
        "rollback_verified": receipt["rollback_verified"],
        "plan_sha256": digest,
    }
