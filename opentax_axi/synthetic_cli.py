"""Synthetic households through the guard and filing tools. Never taxpayer data."""

import argparse
import os
from pathlib import Path

from . import synthetic, synthetic_pipeline
from .contracts import GuardError, PublicCodeError
from .output import emit
from .storage import private_directory, reject_code_location, trusted_path, write_json

NEXT = ["synthetic-pipeline run --help", "synthetic-pipeline generate --help"]


class Parser(argparse.ArgumentParser):
    def error(self, message):
        emit({"status": "error", "code": "USAGE", "next": NEXT})
        raise SystemExit(2)


def main(argv=None):
    os.umask(0o077)
    p = Parser(
        prog="synthetic-pipeline",
        description=__doc__,
        epilog="Examples: synthetic-pipeline; synthetic-pipeline run --help",
    )
    sub = p.add_subparsers(dest="command")
    commands = {}
    for name, description, output in (
        (
            "generate",
            "Write the deterministic synthetic dataset. No upstream command runs.",
            "New private dataset file outside the code checkout.",
        ),
        (
            "run",
            "Create a new synthetic workspace and run every stage. It never opens an "
            "existing workspace and never files, signs, pays or transmits.",
            "New private run directory outside the code checkout; must not exist.",
        ),
    ):
        commands[name] = sub.add_parser(
            name,
            description=description,
            epilog=f"Examples: synthetic-pipeline {name} --help; synthetic-pipeline",
        )
        commands[name].add_argument("--output", required=True, help=output)
        commands[name].add_argument("--seed", type=int, default=0, help="Dataset seed; default 0.")
        commands[name].add_argument(
            "--count", type=int, default=1, help="Households per archetype, 1-50; default 1."
        )
    commands["run"].add_argument(
        "--binary", required=True, help="Explicit OpenTax executable; no PATH lookup."
    )
    args = p.parse_args(argv)
    if args.command is None:
        emit(
            {
                "capability": "synthetic_household_pipeline",
                "archetypes": list(synthetic.ARCHETYPES),
                "tax_year": synthetic.TAX_YEAR,
                "taxpayer_data": False,
                "next": NEXT,
            }
        )
        return 0
    try:
        if args.command == "generate":
            dataset = synthetic.generate(args.seed, args.count)
            target = Path(args.output).absolute()
            reject_code_location(target, "ARTIFACTS_IN_CODE_TREE")
            private_directory(target.parent)
            write_json(target, dataset)
            emit(
                {
                    "status": "synthetic_dataset_created",
                    "households": len(dataset["households"]),
                    "taxpayer_data": False,
                    "next": NEXT,
                }
            )
            return 0
        report = synthetic_pipeline.run(args.output, args.binary, args.seed, args.count)
        households = report["households"]
        emit({"status": report["status"], "households": len(households), "taxpayer_data": False})
        print(f"rows[{len(households)}]{{id,archetype,failed_stage,rejects,decision}}:")
        for item in households:
            rejects = item.get("validation", {}).get("rejected", "unknown")
            print(
                "  "
                + ",".join(
                    [
                        item["id"],
                        item["archetype"],
                        item["failed_stage"] or "none",
                        str(rejects),
                        item["decision"],
                    ]
                )
            )
        emit({"report": str(trusted_path(args.output) / "run.json"), "next": NEXT})
        return 0 if report["status"] == "synthetic_run_verified" else 1
    except (GuardError, PublicCodeError) as exc:
        code = exc.code
    except (OSError, ValueError, TypeError, KeyError):
        code = "SYNTHETIC_PIPELINE_FAILED"
    emit({"status": "error", "code": code, "next": NEXT})
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
