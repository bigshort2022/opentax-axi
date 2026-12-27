"""Small agent-facing entrypoint; private payloads never appear in diagnostics."""

import argparse
import shlex
import shutil
import sys
from pathlib import Path

from .contracts import SUPPORTED_VERSIONS, GuardError, parse_json, sha256
from .guard import apply_plan, prepare, recover
from .output import emit
from .reporting import UNRESOLVED, public_receipt
from .storage import private_directory, regular_bytes


class Parser(argparse.ArgumentParser):
    def error(self, message):
        # argparse messages may contain user-supplied secrets; do not echo them.
        emit(
            {
                "status": "error",
                "code": "USAGE",
                "next": ["opentax-guard --help", "opentax-guard prepare --help"],
            }
        )
        raise SystemExit(2)


def parser():
    p = Parser(
        prog="opentax-guard",
        description="Prepare, approve and verify complete existing-entry updates. No tax-readiness claim.",
        epilog="Examples:\n  opentax-guard\n  opentax-guard prepare --help\n  opentax-guard receipt --plan /private/test/plan.json",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = p.add_subparsers(dest="command")
    prep = sub.add_parser(
        "prepare",
        description="Read-only preparation; no return mutation. All context is required; no implicit defaults.",
        epilog="Examples:\n  opentax-guard prepare --workspace /private/copy --binary /path/opentax --return-id ID --entry-id w2_01 --patch-file /private/patch.json --artifacts /private/plan-1\n  opentax-guard prepare --help",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    for name in ("workspace", "binary", "return-id", "entry-id", "patch-file", "artifacts"):
        prep.add_argument(
            "--" + name,
            required=True,
            help="Required; no default. See README for privacy and context rules.",
        )
    ap = sub.add_parser(
        "apply",
        description="Apply a plan only after exact-hash approval. No approval default; cooperative exclusive writer required.",
        epilog="Examples:\n  opentax-guard apply --plan /private/plan-1/plan.json --approve SHA256\n  opentax-guard apply --help",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--plan", required=True, help="Private prepared plan; no default.")
    ap.add_argument(
        "--approve",
        required=True,
        help="Exact plan SHA-256 reviewed/authorized by caller; no default.",
    )
    rec = sub.add_parser(
        "recover",
        description="Settle one interrupted or recovery-required apply so guarded work can continue. Decides from the stored state; writes to the return only with --restore.",
        epilog="Examples:\n  opentax-guard recover --plan /private/plan-1/plan.json --approve SHA256\n  opentax-guard recover --plan /private/plan-1/plan.json --approve SHA256 --restore STATE_SHA256\n  opentax-guard recover --help",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    rec.add_argument("--plan", required=True, help="Private consumed plan; no default.")
    rec.add_argument("--approve", required=True, help="Exact SHA-256 of that plan; no default.")
    choice = rec.add_mutually_exclusive_group()
    choice.add_argument(
        "--restore",
        metavar="STATE_SHA256",
        help="Approve writing the original entry back when only that entry differs. SHA-256 of the return.json you reviewed; a private copy is kept.",
    )
    choice.add_argument(
        "--accept-current",
        metavar="STATE_SHA256",
        help="Keep the current return state unverified. SHA-256 of the return.json you reviewed.",
    )
    receipt = sub.add_parser(
        "receipt",
        description="Read the historical outcome of one consumed plan; not a current return validation.",
        epilog="Examples:\n  opentax-guard receipt --plan /private/plan-1/plan.json\n  opentax-guard receipt --help",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    receipt.add_argument("--plan", required=True, help="Private plan path; no default.")
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        if args.command is None:
            emit(
                {
                    "capability": "guarded-existing-entry-update",
                    "selected_return": "none",
                    "opentax_available": shutil.which("opentax") is not None,
                    "supported_upstream": list(SUPPORTED_VERSIONS),
                    "next": ["opentax-guard prepare --help", "opentax-guard apply --help"],
                }
            )
            return 0
        if args.command == "prepare":
            prepared = prepare(
                args.workspace,
                args.binary,
                args.return_id,
                args.entry_id,
                args.patch_file,
                args.artifacts,
            )
            result = {
                "status": prepared["status"],
                "plan": prepared["plan"],
                "plan_sha256": prepared["plan_sha256"],
                "changed_field_count": len(prepared["changed_fields"]),
            }
            result["next"] = [
                "opentax-guard apply --plan "
                + shlex.quote(result["plan"])
                + " --approve "
                + result["plan_sha256"],
                "opentax-guard receipt --plan " + shlex.quote(result["plan"]),
            ]
        elif args.command == "apply":
            result = public_receipt(apply_plan(args.plan, args.approve), args.approve)
            following = "recover" if result["status"] in UNRESOLVED else "prepare"
            result["next"] = [
                "opentax-guard receipt --plan " + shlex.quote(args.plan),
                f"opentax-guard {following} --help",
            ]
        elif args.command == "recover":
            settled = public_receipt(
                recover(
                    args.plan,
                    args.approve,
                    restore=args.restore,
                    accept_current=args.accept_current,
                ),
                args.approve,
            )
            result = {**settled, "status": "recovery_settled", "outcome": settled["status"]}
            result["next"] = [
                "opentax-guard receipt --plan " + shlex.quote(args.plan),
                "opentax-guard prepare --help",
            ]
        else:
            plan = Path(args.plan).absolute()
            private_directory(plan.parent)
            digest = sha256(regular_bytes(plan, private=True))
            receipt = parse_json(
                regular_bytes(plan.parent / "receipt.json", private=True).decode("utf-8")
            )
            result = public_receipt(receipt, digest)
            result.update(
                historical_receipt=True,
                next=["opentax-guard prepare --help", "opentax-guard apply --help"],
            )
        emit(result)
        done = ("prepared", "applied_verified", "noop_verified", "recovery_settled")
        return 0 if result["status"] in done else 1
    except GuardError as exc:
        error = {"status": "error", "code": exc.code}
        if exc.plan_sha256 is not None:
            error["plan_sha256"] = exc.plan_sha256
        unsettled = args.command == "recover" or exc.code == "UNRESOLVED_APPLY"
        first = "recover" if unsettled else "prepare"
        error["next"] = [f"opentax-guard {first} --help", "opentax-guard receipt --help"]
        emit(error)
        return 1
    except (OSError, UnicodeError, ValueError, TypeError, KeyError, RecursionError):
        emit(
            {
                "status": "error",
                "code": "LOCAL_INPUT_OR_IO_FAILED",
                "next": ["opentax-guard prepare --help", "opentax-guard receipt --help"],
            }
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
