import copy
import shutil
import tempfile
import unittest
from pathlib import Path

from test_contracts import STATE

from opentax_axi.contracts import GuardError, canonical, forms_from_state, parse_json, sha256
from opentax_axi.guard import apply_plan, prepare


class LocalStoreClient:
    """Public orchestration fixture, not a live-behavior substitute."""

    fail_once = False
    drop_once = False
    drift_once = False
    writes = 0

    def __init__(self, binary, workspace, logs):
        self.state = Path(workspace) / ".state/returns" / STATE["meta"]["returnId"] / "return.json"

    def version(self):
        return "2.0.14"

    def forms(self, rid):
        return forms_from_state(parse_json(self.state.read_text()))

    def inspect(self, node):
        return {
            "nodeType": node,
            "implemented": True,
            "schema": ["amount number"],
            "outputNodes": [],
        }

    def update(self, rid, eid, fields):
        type(self).writes += 1
        state = parse_json(self.state.read_text())
        state["inputs"]["sample"][0]["fields"] = copy.deepcopy(fields)
        if type(self).drop_once:
            del state["inputs"]["sample"][0]["fields"]["source"]
            type(self).drop_once = False
        if type(self).drift_once:
            state["meta"]["external_change"] = True
            type(self).drift_once = False
        self.state.write_text(canonical(state))
        if type(self).fail_once:
            type(self).fail_once = False
            raise GuardError("CLI_FAILED")


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve()
        self.work = self.root / "workspace"
        self.work.mkdir(mode=0o700)
        self.rid = STATE["meta"]["returnId"]
        self.path = self.work / ".state/returns" / self.rid / "return.json"
        self.path.parent.mkdir(parents=True, mode=0o700)
        self.path.write_text(canonical(STATE))
        self.path.chmod(0o600)
        self.binary = self.root / "tool"
        shutil.copyfile("/usr/bin/true", self.binary)
        self.binary.chmod(0o700)
        self.patch = self.root / "patch.json"
        self.patch.write_text('{"amount":11}')
        self.patch.chmod(0o600)
        LocalStoreClient.fail_once = LocalStoreClient.drop_once = LocalStoreClient.drift_once = (
            False
        )
        LocalStoreClient.writes = 0

    def tearDown(self):
        self.temp.cleanup()

    def plan(self, name="plan"):
        return prepare(
            self.work,
            self.binary,
            self.rid,
            "sample_01",
            self.patch,
            self.root / name,
            client_factory=LocalStoreClient,
        )

    def apply(self, prepared):
        return apply_plan(
            prepared["plan"], prepared["plan_sha256"], client_factory=LocalStoreClient
        )

    def test_full_update_verified_and_private(self):
        p = self.plan()
        r = self.apply(p)
        self.assertEqual(r["status"], "applied_verified")
        fields = parse_json(self.path.read_text())["inputs"]["sample"][0]["fields"]
        self.assertEqual(fields, {"amount": 11, "source": "retained", "nested": {"x": 2}})
        self.assertTrue((Path(p["plan"]).parent / "receipt.json").exists())
        for f in (self.root / "plan").rglob("*"):
            self.assertEqual(f.stat().st_mode & 0o077, 0)

    def test_replay_refused(self):
        p = self.plan()
        self.apply(p)
        with self.assertRaises(GuardError):
            self.apply(p)
        self.assertEqual(LocalStoreClient.writes, 1)

    def test_copied_plan_cannot_replay_after_verified_rollback(self):
        p = self.plan()
        copy_dir = self.root / "copied-plan"
        copy_dir.mkdir(mode=0o700)
        copied = copy_dir / "plan.json"
        copied.write_bytes(Path(p["plan"]).read_bytes())
        copied.chmod(0o600)
        LocalStoreClient.fail_once = True
        self.assertEqual(self.apply(p)["status"], "failed_rolled_back")
        writes = LocalStoreClient.writes
        with self.assertRaises(GuardError):
            apply_plan(copied, p["plan_sha256"], client_factory=LocalStoreClient)
        self.assertEqual(LocalStoreClient.writes, writes)

    def test_fresh_authorization_after_rollback_is_distinct(self):
        p = self.plan()
        LocalStoreClient.fail_once = True
        self.apply(p)
        again = self.plan("new-plan")
        self.assertNotEqual(p["plan_sha256"], again["plan_sha256"])
        self.assertEqual(self.apply(again)["status"], "applied_verified")

    def test_noop_does_not_write(self):
        self.patch.write_text('{"amount":10}')
        r = self.apply(self.plan())
        self.assertEqual(r["status"], "noop_verified")
        self.assertEqual(LocalStoreClient.writes, 0)

    def test_stale_state_refused(self):
        p = self.plan()
        self.path.write_text(canonical({**STATE, "extra": True}))
        with self.assertRaises(GuardError):
            self.apply(p)
        self.assertEqual(LocalStoreClient.writes, 0)

    def test_bad_approval_refused(self):
        p = self.plan()
        with self.assertRaises(GuardError):
            apply_plan(p["plan"], "0" * 64, client_factory=LocalStoreClient)
        self.assertEqual(LocalStoreClient.writes, 0)

    def test_tamper_even_with_recomputed_approval_refused(self):
        p = self.plan()
        path = Path(p["plan"])
        d = parse_json(path.read_text())
        d["candidate"] = {"amount": 11}
        path.write_text(canonical(d))
        with self.assertRaises(GuardError):
            apply_plan(path, sha256(path.read_bytes()), client_factory=LocalStoreClient)
        self.assertEqual(LocalStoreClient.writes, 0)

    def test_changed_executable_refused(self):
        p = self.plan()
        self.binary.write_bytes(b"changed")
        with self.assertRaises(GuardError):
            self.apply(p)
        self.assertEqual(LocalStoreClient.writes, 0)

    def test_failure_after_write_rolls_back(self):
        p = self.plan()
        LocalStoreClient.fail_once = True
        r = self.apply(p)
        self.assertEqual(r["status"], "failed_rolled_back")
        self.assertEqual(parse_json(self.path.read_text()), STATE)
        self.assertEqual(LocalStoreClient.writes, 2)

    def test_dropped_fields_roll_back_and_are_not_success(self):
        p = self.plan()
        LocalStoreClient.drop_once = True
        r = self.apply(p)
        self.assertEqual(r["status"], "failed_rolled_back")
        self.assertEqual(parse_json(self.path.read_text()), STATE)

    def test_unrelated_drift_not_overwritten(self):
        p = self.plan()
        LocalStoreClient.drift_once = True
        r = self.apply(p)
        self.assertEqual(r["status"], "recovery_required")
        self.assertEqual(LocalStoreClient.writes, 1)
        self.assertTrue(parse_json(self.path.read_text())["meta"]["external_change"])

    def test_uncertain_process_cleanup_prevents_rollback_race(self):
        p = self.plan()

        class Uncertain(LocalStoreClient):
            def update(inner, *args):
                super().update(*args)
                raise GuardError("CLI_CLEANUP_UNCERTAIN")

        r = apply_plan(p["plan"], p["plan_sha256"], client_factory=Uncertain)
        self.assertEqual(r["status"], "recovery_required")
        self.assertFalse(r["verified"])
        self.assertEqual(Uncertain.writes, 1)

    def test_log_failure_with_uncertain_writer_does_not_invoke_rollback(self):
        from unittest.mock import patch

        from opentax_axi.client import Client
        from opentax_axi.runner import RunResult

        p = self.plan()
        root = self.root

        class UncertainLog(LocalStoreClient):
            def update(inner, *args):
                super().update(*args)
                client = Client("/usr/bin/true", root, root / "uncertain-log")
                with (
                    patch(
                        "opentax_axi.client.run_bounded",
                        return_value=RunResult(-9, b"", b"", "CLI_CLEANUP_UNCERTAIN"),
                    ),
                    patch(
                        "opentax_axi.client.write_json", side_effect=OSError("injected full disk")
                    ),
                ):
                    client.call(["version"])

        r = apply_plan(p["plan"], p["plan_sha256"], client_factory=UncertainLog)
        self.assertEqual(r["status"], "recovery_required")
        self.assertFalse(r["verified"])
        self.assertFalse(r["rollback_verified"])
        self.assertFalse(r["recovery_allowed"])
        self.assertEqual(UncertainLog.writes, 1)

    def test_missing_target_is_not_recreated_during_recovery(self):
        p = self.plan()

        class Missing(LocalStoreClient):
            def update(inner, *args):
                super().update(*args)
                state = parse_json(inner.state.read_text())
                state["inputs"]["sample"] = []
                inner.state.write_text(canonical(state))

        r = apply_plan(p["plan"], p["plan_sha256"], client_factory=Missing)
        self.assertEqual(r["status"], "recovery_required")
        self.assertFalse(r["verified"])
        self.assertEqual(parse_json(self.path.read_text())["inputs"]["sample"], [])

    def test_unverifiable_rollback_is_never_success(self):
        p = self.plan()

        class BadReadback(LocalStoreClient):
            wrote = False

            def update(inner, *args):
                super().update(*args)
                inner.wrote = True

            def forms(inner, rid):
                if inner.wrote:
                    raise GuardError("BAD_READBACK")
                return super().forms(rid)

        r = apply_plan(p["plan"], p["plan_sha256"], client_factory=BadReadback)
        self.assertEqual(r["status"], "recovery_required")
        self.assertFalse(r["verified"])
        self.assertFalse(r["rollback_verified"])

    def test_unsupported_store_shape_refused(self):
        self.path.write_text("null")
        with self.assertRaises(GuardError):
            self.plan()
        self.assertEqual(LocalStoreClient.writes, 0)

    def test_nonprivate_plan_refused(self):
        p = self.plan()
        Path(p["plan"]).chmod(0o644)
        with self.assertRaises(GuardError):
            self.apply(p)
        self.assertEqual(LocalStoreClient.writes, 0)

    def test_symlink_plan_refused(self):
        p = self.plan()
        link = self.root / "linked-plan"
        link.symlink_to(p["plan"])
        with self.assertRaises(GuardError):
            apply_plan(link, p["plan_sha256"], client_factory=LocalStoreClient)
        self.assertEqual(LocalStoreClient.writes, 0)

    def test_unsupported_version_never_writes(self):
        class Unsupported(LocalStoreClient):
            def version(inner):
                return "2.0.99"

        with self.assertRaises(GuardError):
            prepare(
                self.work,
                self.binary,
                self.rid,
                "sample_01",
                self.patch,
                self.root / "unsupported",
                client_factory=Unsupported,
            )
        self.assertEqual(Unsupported.writes, 0)

    def test_version_change_between_prepare_and_apply_is_refused(self):
        plan = self.plan()

        class Changed(LocalStoreClient):
            def version(inner):
                return "2.0.13"

        with self.assertRaises(GuardError):
            apply_plan(plan["plan"], plan["plan_sha256"], client_factory=Changed)
        self.assertEqual(Changed.writes, 0)

    def test_unsupported_schema_never_writes(self):
        class Unsupported(LocalStoreClient):
            def inspect(inner, node):
                return {"nodeType": node, "implemented": False, "schema": []}

        with self.assertRaises(GuardError):
            prepare(
                self.work,
                self.binary,
                self.rid,
                "sample_01",
                self.patch,
                self.root / "unsupported",
                client_factory=Unsupported,
            )
        self.assertEqual(Unsupported.writes, 0)

    def test_cli_store_disagreement_never_writes(self):
        class Disagrees(LocalStoreClient):
            def forms(inner, rid):
                forms = super().forms(rid)
                forms[0]["fields"]["amount"] += 2
                return forms

        with self.assertRaises(GuardError):
            prepare(
                self.work,
                self.binary,
                self.rid,
                "sample_01",
                self.patch,
                self.root / "disagrees",
                client_factory=Disagrees,
            )
        self.assertEqual(Disagrees.writes, 0)

    def test_rejected_write_is_verified_unchanged_not_success(self):
        plan = self.plan()

        class Rejected(LocalStoreClient):
            def update(inner, *args):
                raise GuardError("CLI_FAILED")

        result = apply_plan(plan["plan"], plan["plan_sha256"], client_factory=Rejected)
        self.assertEqual(result["status"], "failed_unchanged")
        self.assertFalse(result["verified"])
        self.assertEqual(parse_json(self.path.read_text()), STATE)

    def test_drift_during_readback_is_not_success_or_overwritten(self):
        plan = self.plan()

        class Drifts(LocalStoreClient):
            wrote = False

            def update(inner, *args):
                super().update(*args)
                inner.wrote = True

            def forms(inner, rid):
                observed = super().forms(rid)
                if inner.wrote:
                    state = parse_json(inner.state.read_text())
                    state["meta"]["external_change"] = True
                    inner.state.write_text(canonical(state))
                return observed

        result = apply_plan(plan["plan"], plan["plan_sha256"], client_factory=Drifts)
        self.assertEqual(result["status"], "recovery_required")
        self.assertFalse(result["verified"])
        self.assertEqual(Drifts.writes, 1)

    def test_ineffective_rollback_cannot_claim_recovery(self):
        plan = self.plan()

        class Ineffective(LocalStoreClient):
            attempt = 0

            def update(inner, *args):
                inner.attempt += 1
                if inner.attempt == 1:
                    super().update(*args)
                    state = parse_json(inner.state.read_text())
                    del state["inputs"]["sample"][0]["fields"]["source"]
                    inner.state.write_text(canonical(state))

        result = apply_plan(plan["plan"], plan["plan_sha256"], client_factory=Ineffective)
        self.assertEqual(result["status"], "recovery_required")
        self.assertFalse(result["verified"])
        self.assertFalse(result["rollback_verified"])

    def test_lock_refused(self):
        p = self.plan()
        (self.work / ".state/.opentax-axi.lock").touch(mode=0o600)
        with self.assertRaises(GuardError):
            self.apply(p)
        self.assertEqual(LocalStoreClient.writes, 0)

    def test_symlink_state_refused(self):
        data = self.path.read_bytes()
        other = self.root / "other.json"
        other.write_bytes(data)
        self.path.unlink()
        self.path.symlink_to(other)
        with self.assertRaises(GuardError):
            self.plan()

    def test_artifacts_inside_code_checkout_are_refused_before_creation(self):
        from uuid import uuid4

        code_root = Path(__file__).resolve().parents[1]
        destination = code_root / (".blocked-live-artifact-" + uuid4().hex)
        try:
            with self.assertRaises(GuardError) as error:
                prepare(
                    self.work,
                    self.binary,
                    self.rid,
                    "sample_01",
                    self.patch,
                    destination,
                    client_factory=LocalStoreClient,
                )
            self.assertEqual(error.exception.code, "ARTIFACTS_IN_CODE_TREE")
            self.assertFalse(destination.exists())
        finally:
            if destination.exists():
                shutil.rmtree(destination)

    def test_copied_unconsumed_plan_inside_code_is_refused_before_writes(self):
        from uuid import uuid4

        plan = self.plan()
        directory = Path(__file__).resolve().parents[1] / (".blocked-apply-" + uuid4().hex)
        directory.mkdir(mode=0o700)
        copied = directory / "plan.json"
        copied.write_bytes(Path(plan["plan"]).read_bytes())
        copied.chmod(0o600)
        try:
            with self.assertRaises(GuardError) as error:
                apply_plan(copied, plan["plan_sha256"], client_factory=LocalStoreClient)
            self.assertEqual(error.exception.code, "ARTIFACTS_IN_CODE_TREE")
            self.assertEqual(LocalStoreClient.writes, 0)
            self.assertFalse((directory / "receipt.json").exists())
            self.assertFalse((directory / "apply-commands").exists())
            self.assertFalse((self.work / ".state/.opentax-axi").exists())
        finally:
            shutil.rmtree(directory)

    def test_state_workspace_in_code_is_refused_before_lock_or_artifacts(self):
        from uuid import uuid4

        workspace = Path(__file__).resolve().parents[1] / (".blocked-state-" + uuid4().hex)
        state = workspace / ".state/returns" / self.rid / "return.json"
        state.parent.mkdir(mode=0o700, parents=True)
        state.write_text(canonical(STATE))
        state.chmod(0o600)
        try:
            with self.assertRaises(GuardError) as error:
                prepare(
                    workspace,
                    self.binary,
                    self.rid,
                    "sample_01",
                    self.patch,
                    self.root / "state-in-code",
                    client_factory=LocalStoreClient,
                )
            self.assertEqual(error.exception.code, "WORKSPACE_IN_CODE_TREE")
            self.assertFalse((workspace / ".state/.opentax-axi.lock").exists())
            self.assertFalse((self.root / "state-in-code").exists())
        finally:
            shutil.rmtree(workspace)

    def test_nonprivate_patch_refused(self):
        self.patch.chmod(0o644)
        with self.assertRaises(GuardError):
            self.plan()

    def test_invalid_identifiers_refused(self):
        for rid, eid in [("../outside", "sample_01"), (self.rid, "../entry")]:
            with self.assertRaises(GuardError):
                prepare(
                    self.work,
                    self.binary,
                    rid,
                    eid,
                    self.patch,
                    self.root / "bad",
                    client_factory=LocalStoreClient,
                )


if __name__ == "__main__":
    unittest.main()
