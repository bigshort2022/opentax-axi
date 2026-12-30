import copy
import shutil
import tempfile
import unittest
from pathlib import Path

from test_contracts import STATE

from opentax_axi.contracts import GuardError, canonical, forms_from_state, parse_json, sha256
from opentax_axi.guard import apply_plan, prepare, recover
from opentax_axi.storage import workspace_lock


class LocalStoreClient:
    """Public orchestration fixture, not a live-behavior substitute."""

    fail_once = False
    drop_once = False
    drift_once = False
    writes = 0

    def __init__(self, binary, workspace, logs, writer_lock=None):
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

    def test_float_spelling_of_stored_number_is_a_noop(self):
        self.patch.write_text('{"amount":10.0}')
        p = self.plan()
        self.assertEqual(p["changed_fields"], [])
        self.assertEqual(self.apply(p)["status"], "noop_verified")
        self.assertEqual(LocalStoreClient.writes, 0)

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

    def test_failed_write_with_drift_during_unchanged_readback_stays_unresolved(self):
        plan = self.plan()

        class RejectedThenDrifts(LocalStoreClient):
            attempted = False

            def update(inner, *args):
                inner.attempted = True
                raise GuardError("CLI_FAILED")

            def forms(inner, rid):
                observed = super().forms(rid)
                if inner.attempted:
                    state = parse_json(inner.state.read_text())
                    state["meta"]["external_change"] = True
                    inner.state.write_text(canonical(state))
                return observed

        result = apply_plan(plan["plan"], plan["plan_sha256"], client_factory=RejectedThenDrifts)
        drifted = self.path.read_bytes()
        self.assertEqual(result["status"], "recovery_required")
        self.assertFalse(result["verified"])
        self.assertFalse(result["rollback_verified"])
        self.assertEqual(RejectedThenDrifts.writes, 0)
        self.assertEqual(parse_json(self.ledger_record(plan).read_text()), result)
        self.assertTrue(parse_json(drifted.decode("utf-8"))["meta"]["external_change"])
        self.assert_blocked_by(plan, "next")
        self.assertEqual(self.path.read_bytes(), drifted)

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
        with workspace_lock(self.work):
            with self.assertRaises(GuardError) as ctx:
                self.apply(p)
        self.assertEqual(ctx.exception.code, "WORKSPACE_BUSY")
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

    def ledger_record(self, prepared):
        consumed = self.work / ".state/.opentax-axi/consumed"
        return consumed / (prepared["plan_sha256"] + ".json")

    def interrupt(self, prepared, mutate=None):
        """Kill the apply after its write, as a terminated guard would leave it."""

        class Interrupted(LocalStoreClient):
            def update(inner, *args):
                if mutate is None:
                    raise KeyboardInterrupt
                super().update(*args)
                state = parse_json(inner.state.read_text())
                mutate(state)
                inner.state.write_text(canonical(state))
                raise KeyboardInterrupt

        with self.assertRaises(KeyboardInterrupt):
            apply_plan(prepared["plan"], prepared["plan_sha256"], client_factory=Interrupted)
        LocalStoreClient.writes = 0

    def recover(self, prepared, **options):
        return recover(
            prepared["plan"], prepared["plan_sha256"], client_factory=LocalStoreClient, **options
        )

    def assert_blocked_by(self, prepared, name):
        with self.assertRaises(GuardError) as error:
            self.plan(name)
        self.assertEqual(error.exception.code, "UNRESOLVED_APPLY")
        self.assertEqual(error.exception.plan_sha256, prepared["plan_sha256"])

    def assert_refused(self, code, operation):
        with self.assertRaises(GuardError) as error:
            operation()
        self.assertEqual(error.exception.code, code)

    def test_interrupted_apply_blocks_new_plans_and_other_applies(self):
        waiting = self.plan("waiting")
        interrupted = self.plan("interrupted")
        self.interrupt(interrupted)
        self.assert_blocked_by(interrupted, "next")
        with self.assertRaises(GuardError) as error:
            self.apply(waiting)
        self.assertEqual(error.exception.code, "UNRESOLVED_APPLY")
        self.assertEqual(LocalStoreClient.writes, 0)
        # The refusal consumed nothing: not the artifact path, not the waiting approval.
        self.assertEqual(self.recover(interrupted)["status"], "failed_unchanged")
        self.plan("next")
        self.assertEqual(self.apply(waiting)["status"], "applied_verified")

    def test_recovery_required_blocks_new_plans(self):
        p = self.plan()
        LocalStoreClient.drift_once = True
        self.assertEqual(self.apply(p)["status"], "recovery_required")
        self.assert_blocked_by(p, "next")

    def test_truncated_ledger_record_blocks_and_is_recoverable(self):
        p = self.plan()
        self.interrupt(p)
        self.ledger_record(p).write_text("")
        (Path(p["plan"]).parent / "receipt.json").unlink()
        self.assert_blocked_by(p, "next")
        self.assertEqual(self.recover(p)["status"], "failed_unchanged")
        self.plan("after")

    def test_leftover_temporary_ledger_file_does_not_block(self):
        p = self.plan()
        self.apply(p)
        leftover = self.ledger_record(p).with_name(".receipt-" + "0" * 32)
        leftover.write_text("")
        leftover.chmod(0o600)
        self.plan("after")

    def test_recover_settles_a_landed_change_without_writing(self):
        p = self.plan()
        self.interrupt(p, lambda state: None)
        result = self.recover(p)
        self.assertEqual(result["status"], "applied_verified")
        self.assertTrue(result["verified"])
        self.assertEqual(LocalStoreClient.writes, 0)
        self.assertEqual(parse_json(self.ledger_record(p).read_text()), result)
        self.assertEqual(parse_json((Path(p["plan"]).parent / "receipt.json").read_text()), result)
        self.plan("after")

    def state_hash(self):
        return sha256(self.path.read_bytes())

    def test_restore_is_bound_to_reviewed_state_and_keeps_it(self):
        p = self.plan()
        # A later edit to the same entry, not a partial write of this plan.
        self.interrupt(p, lambda state: state["inputs"]["sample"][0]["fields"].update(amount=500))
        reviewed = self.path.read_bytes()
        self.assert_refused("STATE_NOT_REVIEWED", lambda: self.recover(p, restore="0" * 64))
        self.assertEqual(LocalStoreClient.writes, 0)
        self.assertEqual(self.path.read_bytes(), reviewed)
        self.recover(p, restore=sha256(reviewed))
        kept = list(Path(p["plan"]).parent.glob("replaced-*.return.json"))
        self.assertEqual([f.read_bytes() for f in kept], [reviewed])
        self.assertEqual(kept[0].stat().st_mode & 0o077, 0)

    def test_restore_refuses_a_change_made_while_recovery_was_running(self):
        p = self.plan()
        self.interrupt(p, lambda state: state["inputs"]["sample"][0]["fields"].pop("source"))
        reviewed = self.state_hash()

        class Drifts(LocalStoreClient):
            def version(inner):
                state = parse_json(inner.state.read_text())
                state["inputs"]["sample"][0]["fields"]["amount"] = 77
                inner.state.write_text(canonical(state))
                return super().version()

        self.assert_refused(
            "STATE_NOT_REVIEWED",
            lambda: recover(p["plan"], p["plan_sha256"], restore=reviewed, client_factory=Drifts),
        )
        self.assertEqual(Drifts.writes, 0)
        fields = parse_json(self.path.read_text())["inputs"]["sample"][0]["fields"]
        self.assertEqual(fields["amount"], 77)

    def test_partial_target_is_restored_only_with_separate_approval(self):
        p = self.plan()
        self.interrupt(p, lambda state: state["inputs"]["sample"][0]["fields"].pop("source"))
        self.assert_refused("RESTORE_NOT_APPROVED", lambda: self.recover(p))
        self.assertEqual(LocalStoreClient.writes, 0)
        self.assert_blocked_by(p, "next")
        result = self.recover(p, restore=self.state_hash())
        self.assertEqual(result["status"], "failed_rolled_back")
        self.assertFalse(result["verified"])
        self.assertEqual(LocalStoreClient.writes, 1)
        self.assertEqual(parse_json(self.path.read_text()), STATE)
        self.plan("after")

    def test_failed_restore_stays_unresolved(self):
        p = self.plan()
        self.interrupt(p, lambda state: state["inputs"]["sample"][0]["fields"].pop("source"))
        LocalStoreClient.drop_once = True
        self.assert_refused(
            "ROLLBACK_STATE_MISMATCH", lambda: self.recover(p, restore=self.state_hash())
        )
        self.assert_blocked_by(p, "next")
        result = self.recover(p, restore=self.state_hash())
        self.assertEqual(result["status"], "failed_rolled_back")

    def test_unrelated_drift_is_never_overwritten_by_recovery(self):
        p = self.plan()
        self.interrupt(p, lambda state: state["meta"].update(external_change=True))
        drifted = self.path.read_bytes()
        for restore in (None, sha256(drifted)):
            with self.subTest(restore=restore):
                self.assert_refused("UNRELATED_DRIFT", lambda: self.recover(p, restore=restore))
        self.assertEqual(self.path.read_bytes(), drifted)
        self.assertEqual(LocalStoreClient.writes, 0)

    def test_missing_target_is_never_recreated_by_recovery(self):
        p = self.plan()
        self.interrupt(p, lambda state: state["inputs"]["sample"].clear())
        self.assert_refused("UNRELATED_DRIFT", lambda: self.recover(p, restore=self.state_hash()))
        self.assertEqual(LocalStoreClient.writes, 0)

    def test_accepting_current_state_is_bound_to_reviewed_bytes(self):
        p = self.plan()
        self.interrupt(p, lambda state: state["meta"].update(external_change=True))
        reviewed = sha256(self.path.read_bytes())
        self.assert_refused("STATE_NOT_REVIEWED", lambda: self.recover(p, accept_current="0" * 64))
        self.assert_blocked_by(p, "next")
        result = self.recover(p, accept_current=reviewed)
        self.assertEqual(result["status"], "accepted_unverified")
        self.assertFalse(result["verified"])
        self.assertFalse(result["rollback_verified"])
        self.assertEqual(sha256(self.path.read_bytes()), reviewed)
        self.plan("after")

    def test_unparseable_state_can_be_accepted_but_not_classified(self):
        p = self.plan()
        self.interrupt(p)
        self.path.write_text('{"meta":')
        self.assert_refused("INVALID_JSON", lambda: self.recover(p, restore=self.state_hash()))
        self.assertEqual(LocalStoreClient.writes, 0)
        result = self.recover(p, accept_current=sha256(self.path.read_bytes()))
        self.assertEqual(result["status"], "accepted_unverified")

    def test_recovery_refuses_disagreement_between_store_and_listing(self):
        p = self.plan()
        self.interrupt(p)

        class Disagrees(LocalStoreClient):
            def forms(inner, rid):
                forms = super().forms(rid)
                forms[0]["fields"]["amount"] += 2
                return forms

        self.assert_refused(
            "CLI_STORE_DISAGREEMENT",
            lambda: recover(p["plan"], p["plan_sha256"], client_factory=Disagrees),
        )
        self.assert_blocked_by(p, "next")

    def test_only_an_unresolved_consumed_plan_can_be_recovered(self):
        p = self.plan()
        self.assert_refused("PLAN_NOT_CONSUMED", lambda: self.recover(p))
        self.apply(p)
        self.assert_refused("ALREADY_SETTLED", lambda: self.recover(p))
        self.assert_refused(
            "APPROVAL_MISMATCH",
            lambda: recover(p["plan"], "0" * 64, client_factory=LocalStoreClient),
        )

    def test_recovered_plan_cannot_be_applied_again(self):
        p = self.plan()
        self.interrupt(p)
        self.recover(p)
        self.assert_refused("PLAN_ALREADY_CONSUMED", lambda: self.apply(p))
        self.assertEqual(LocalStoreClient.writes, 0)

    def test_recovery_waits_for_a_surviving_writer(self):
        p = self.plan()
        self.interrupt(p)
        with workspace_lock(self.work):
            self.assert_refused("WORKSPACE_BUSY", lambda: self.recover(p))

    def test_recovery_refuses_a_changed_executable(self):
        p = self.plan()
        self.interrupt(p)
        self.binary.write_bytes(b"changed")
        self.assert_refused("CONTEXT_OR_EXECUTABLE_CHANGED", lambda: self.recover(p))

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
