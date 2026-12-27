"""Bounded, shell-free calls to the selected OpenTax executable."""

import json
import re
from pathlib import Path

from .contracts import MAX_JSON_BYTES, GuardError, canonical, identifier, parse_json
from .runner import run_bounded
from .storage import private_directory, write_json


class Client:
    def __init__(self, binary, workspace, logs, writer_lock=None):
        self.binary, self.workspace = str(binary), str(workspace)
        self.writer_lock = writer_lock
        logs = Path(logs)
        # A refused or interrupted attempt leaves its logs; a retry appends after them.
        self.logs = private_directory(logs, create=not logs.exists())
        self.sequence = sum(1 for _ in self.logs.iterdir())

    def call(self, args, writable=(), keep_fds=()):
        """Run one upstream command with no network and writes only under `writable`."""
        self.sequence += 1
        if not Path("/usr/bin/sandbox-exec").is_file():
            raise GuardError("ISOLATION_UNAVAILABLE")
        profile = "(version 1) (allow default) (deny network*) (deny file-write*)"
        for path in writable:
            profile += (
                " (allow file-write* (subpath " + json.dumps(str(path), ensure_ascii=False) + "))"
            )
        result = run_bounded(
            ["/usr/bin/sandbox-exec", "-p", profile, self.binary, *args],
            cwd=self.workspace,
            timeout=45,
            max_output=MAX_JSON_BYTES,
            keep_fds=keep_fds,
        )
        process_error = GuardError(result.fault) if result.fault else None
        try:
            write_json(
                self.logs / f"{self.sequence:03d}.json",
                {
                    "command": args[:2],
                    "exit": result.returncode,
                    "fault": result.fault,
                    "stdout": result.stdout[:MAX_JSON_BYTES].decode(errors="replace"),
                    "stderr": result.stderr[:MAX_JSON_BYTES].decode(errors="replace"),
                },
            )
        except Exception as exc:
            if process_error is not None and not process_error.recovery_allowed:
                # Logging failure cannot erase a possibly surviving writer.
                raise process_error from exc
            raise
        if process_error is not None:
            raise process_error
        if result.returncode != 0:
            raise GuardError("CLI_FAILED")
        return result.stdout.decode("utf-8")

    def version(self):
        text = self.call(["version"]).strip()
        match = re.fullmatch(r"opentax (\d+\.\d+\.\d+)", text)
        if match is None:
            raise GuardError("UNEXPECTED_VERSION_FORMAT")
        return match.group(1)

    def forms(self, rid):
        return parse_json(self.call(["form", "list", "--returnId", rid, "--json"]))

    def inspect(self, node):
        return parse_json(self.call(["node", "inspect", "--node_type", node, "--json"]))

    def update(self, rid, eid, fields):
        selected = Path(self.workspace) / ".state" / "returns" / identifier(rid, True)
        # The writer inherits the workspace lock, so the lock outlives a killed guard.
        self.call(
            ["form", "update", "--returnId", rid, "--entryId", eid, canonical(fields)],
            writable=[selected],
            keep_fds=() if self.writer_lock is None else (self.writer_lock,),
        )
