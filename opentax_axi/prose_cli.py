"""Opt-in local prose research; not a filing tool or general AXI wrapper."""

import argparse
import os
from pathlib import Path

from . import prose_study as study
from .contracts import GuardError
from .output import emit
from .prose import PHASES
from .storage import private_directory, write_json


class Parser(argparse.ArgumentParser):
    def error(self, message):
        emit(
            {
                "status": "error",
                "code": "USAGE",
                "next": ["prose-study --help", "prose-study status --help"],
            }
        )
        raise SystemExit(2)


def main(argv=None):
    os.umask(0o077)
    p = Parser(
        prog="prose-study",
        description=__doc__,
        epilog="Examples: prose-study; prose-study status --run /private/study",
    )
    subs = p.add_subparsers(dest="command")
    commands = {}
    for name in ["init", "collect", "run", "freeze", "status", "reviews"]:
        commands[name] = subs.add_parser(
            name,
            description="Explicit private context; no automatic deployment.",
            epilog=f"Examples: prose-study {name} --help; prose-study status --run /private/study",
        )
        commands[name].add_argument(
            "--run",
            required=True,
            help="Owner-private study directory; no implicit latest selection.",
        )
    for name in [
        "workspace",
        "binary",
        "return-id",
        "entry-id",
        "field",
        "endpoint",
        "model",
        "observer",
    ]:
        commands["init"].add_argument(
            "--" + name, required=True, help="Explicit context; no default."
        )
    commands["run"].add_argument("--phase", required=True, choices=PHASES)
    commands["freeze"].add_argument("--guidance", required=True)
    commands["reviews"].add_argument("--file", required=True)
    args = p.parse_args(argv)
    if args.command is None:
        emit(
            {
                "capability": "local_raw_prose_study",
                "selected_run": "none",
                "trust": "not_established",
                "next": ["prose-study init --help", "prose-study status --help"],
            }
        )
        return 0
    run = Path(args.run).absolute()
    try:
        if args.command == "init":
            study.check_location(run, args.workspace)
            study.check_location(args.observer, args.workspace)
            if not run.exists():
                private_directory(run, create=True)
            if not Path(args.observer).exists():
                private_directory(args.observer, create=True)
            if not (run / "observer.json").exists():
                write_json(
                    run / "observer.json", {"directory": str(Path(args.observer).absolute())}
                )
            config = {
                k: getattr(args, k.replace("-", "_"))
                for k in [
                    "workspace",
                    "binary",
                    "return_id",
                    "entry_id",
                    "field",
                    "endpoint",
                    "model",
                ]
            }
            study.configure(run, config)
            result = {"status": "configured", "planned_attempts": 36}
        elif args.command == "collect":
            result = {"status": "evidence_frozen", "packets": study.collect(run)}
        elif args.command == "run":
            result = study.run_phase(run, args.phase)
        elif args.command == "freeze":
            study.freeze_guidance(run, args.guidance)
            result = {"status": "guidance_frozen", "holdout_opened": False}
        elif args.command == "reviews":
            result = study.import_reviews(run, args.file)
        else:
            result = study.progress(
                run,
                study.read(run / "status.json")["stage"],
                study.read(run / "status.json")["phase"],
            )
        emit({**result, "next": ["prose-study status --help", "prose-study reviews --help"]})
        return 0
    except (OSError, ValueError, GuardError, KeyError, TypeError, AssertionError):
        if (run / "config.json").exists():
            try:
                study.update(run, "blocked", getattr(args, "phase", "baseline"))
            except (OSError, ValueError, GuardError, KeyError, TypeError):
                pass
        emit(
            {
                "status": "error",
                "code": "STUDY_FAILED",
                "next": ["prose-study status --help", "prose-study --help"],
            }
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
