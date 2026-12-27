"""Read-only filing queue and draft fingerprints; no tax calculation or filing."""

import argparse
from pathlib import Path

from . import capabilities, filing_matrix, package_review
from .contracts import GuardError, PublicCodeError, parse_json, sha256
from .filing_view import render
from .output import emit
from .storage import (
    private_directory,
    regular_bytes,
    reject_code_location,
    write_exclusive,
    write_json,
)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        emit(
            {
                "status": "error",
                "code": "USAGE",
                "next": ["filing-workflow --help", "filing-workflow queue --help"],
            }
        )
        raise SystemExit(2)


def read_private(path):
    return parse_json(regular_bytes(path, private=True, limit=1024 * 1024).decode("utf-8"))


def destination(path, outside=None):
    path = Path(path).absolute()
    reject_code_location(path, "ARTIFACTS_IN_CODE_TREE")
    private_directory(path.parent)
    if outside is not None:
        root = Path(outside).resolve(strict=True)
        if path.resolve() == root or root in path.resolve().parents:
            raise PublicCodeError("OUTPUT_INSIDE_SELECTED_PACKAGE")
    return path


def main(argv=None):
    p = Parser(
        prog="filing-workflow",
        description=__doc__,
        epilog="Examples: filing-workflow; filing-workflow queue --help",
    )
    sub = p.add_subparsers(dest="command")
    commands = {}
    for name in [
        "template",
        "queue",
        "render",
        "capabilities",
        "package-capture",
        "package-verify",
    ]:
        commands[name] = sub.add_parser(
            name,
            description="Explicit private context; no automatic tax approval or transmission.",
            epilog=f"Examples: filing-workflow {name} --help; filing-workflow queue --matrix /private/filing-matrix.json",
        )
    commands["template"].add_argument(
        "--output",
        required=True,
        help="New private derived matrix; never overwrite authoritative controls.",
    )
    for name in ["queue", "render"]:
        commands[name].add_argument(
            "--matrix",
            required=True,
            help="Explicit owner-private filing-matrix/1 JSON; no newest/default selection.",
        )
    commands["render"].add_argument(
        "--output",
        required=True,
        help="New private offline HTML; parent must be owner-private and outside code.",
    )
    for name in ["package-capture", "package-verify"]:
        for flag in ["root", "return-ref", "jurisdiction"]:
            commands[name].add_argument(
                "--" + flag, required=True, help="Caller-selected package context, no default."
            )
        commands[name].add_argument("--tax-year", required=True, type=int)
    commands["package-capture"].add_argument(
        "--file",
        action="append",
        required=True,
        help="Selected relative file; repeat explicitly, no glob expansion.",
    )
    commands["package-capture"].add_argument(
        "--output", required=True, help="New private manifest outside selected package and code."
    )
    commands["package-verify"].add_argument(
        "--manifest",
        required=True,
        help="Trusted original private manifest; hashes are not authentication.",
    )
    args = p.parse_args(argv)
    if args.command is None:
        emit(
            {
                "capability": "filing-first-read-only",
                "selected_matrix": "none",
                "supported_scope": "preparation_queue_and_draft_fingerprints",
                "next": ["filing-workflow queue --help", "filing-workflow capabilities --help"],
            }
        )
        return 0
    try:
        if args.command == "template":
            target = destination(args.output)
            write_json(target, filing_matrix.empty_matrix())
            result = {
                "status": "unknown_template_created",
                "rows": 8,
                "taxpayer_facts_inferred": False,
            }
        elif args.command in ["queue", "render"]:
            raw = regular_bytes(args.matrix, private=True, limit=1024 * 1024)
            assessment = filing_matrix.assess(parse_json(raw.decode("utf-8")))
            if args.command == "render":
                target = destination(args.output)
                write_exclusive(target, render(assessment, sha256(raw)).encode())
                result = {
                    "status": "private_preparation_view_created",
                    "rows": len(assessment["rows"]),
                    "filing_authorized": False,
                }
            else:
                emit(
                    {
                        "status": "preparation_assessed",
                        "rows": len(assessment["rows"]),
                        "filing_authorized": False,
                    }
                )
                print(
                    "rows["
                    + str(len(assessment["rows"]))
                    + "]{tax_year,jurisdiction,decision,blockers}:"
                )
                for row in assessment["rows"]:
                    print(
                        "  "
                        + str(row["tax_year"])
                        + ","
                        + row["jurisdiction"]
                        + ","
                        + row["decision"]
                        + ","
                        + str(len(row["blocking_issue_ids"]))
                    )
                result = {
                    "next": ["filing-workflow render --help", "filing-workflow capabilities --help"]
                }
        elif args.command == "capabilities":
            report = capabilities.report()
            emit(
                {
                    "status": "historical_public_evidence",
                    "verified_end_to_end_rows": sum(
                        r["coverage"] == "verified" for r in report["rows"]
                    ),
                    "personal_readiness_assessed": False,
                }
            )
            print("rows[8]{tax_year,jurisdiction,coverage,decision}:")
            for row in report["rows"]:
                print(
                    "  "
                    + str(row["tax_year"])
                    + ","
                    + row["jurisdiction"]
                    + ","
                    + row["coverage"]
                    + ","
                    + row["decision"]
                )
            result = {
                "next": ["filing-workflow queue --help", "filing-workflow package-capture --help"]
            }
        else:
            context = {
                "return_ref": args.return_ref,
                "tax_year": args.tax_year,
                "jurisdiction": args.jurisdiction,
            }
            if args.command == "package-capture":
                target = destination(args.output, args.root)
                manifest = package_review.capture(args.root, args.file, context)
                write_json(target, manifest)
                result = {
                    "status": "draft_fingerprint_captured",
                    "files": len(manifest["files"]),
                    "digest": manifest["digest"],
                    "filing_authorized": False,
                }
            else:
                manifest = read_private(args.manifest)
                package_review.verify(args.root, manifest, context)
                result = {
                    "status": "selected_bytes_and_context_match",
                    "files": len(manifest["files"]),
                    "digest": manifest["digest"],
                    "filing_authorized": False,
                }
        if "next" not in result:
            result["next"] = [
                "filing-workflow queue --help",
                "filing-workflow package-verify --help",
            ]
        emit(result)
        return 0
    except (GuardError, PublicCodeError) as exc:
        # Fixed contract codes carry no supplied value; untyped failures might, so collapse.
        code = exc.code
    except (OSError, ValueError, TypeError, KeyError):
        code = "FILING_WORKFLOW_CHECK_FAILED"
    emit(
        {
            "status": "error",
            "code": code,
            "next": ["filing-workflow --help", "filing-workflow queue --help"],
        }
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
