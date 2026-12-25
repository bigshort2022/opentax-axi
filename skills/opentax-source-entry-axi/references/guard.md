# Guarded update usage

Requires the tested checkout's `scripts/opentax-guard` on PATH, macOS `sandbox-exec`, Python 3.11+ and a verified OpenTax executable (2.0.14 or 2.7.0). Other versions/platforms fail closed. No runtime packages are installed.

Use explicit user-selected context; variables below are placeholders, not authorization:

```bash
umask 077
opentax-guard prepare --workspace "$WORKSPACE" --binary "$OPENTAX_BINARY" \
  --return-id "$RETURN_ID" --entry-id "$ENTRY_ID" \
  --patch-file "$PRIVATE_PATCH_FILE" --artifacts "$NEW_PRIVATE_PLAN_DIR"
```

The patch file must be owner-only (0600), regular, non-symlinked and valid JSON with unique keys. Object patches preserve existing sibling keys recursively. Array-row changes and scalar/container shape changes are refused; identical arrays are no-ops. A scalar keeps its stored JSON type, a stored null is not replaced, and respelling a number (`50000.0` for `50000`) is a no-op. Its parent and all plan artifacts stay in the authorized private workspace, never the skill checkout or a public repo. The artifact directory must not already exist. Preserve money precision in workpapers and round only at the supported reporting boundary.

Prepare is read-only for return data. Review `plan.json` (including complete original/candidate fields and bound workspace/executable/return), `before.return.json`, the live observed schema and source bridge. Output is compact TOON with `plan` and `plan_sha256`. Do not print the private plan or payload into general logs.

After exact-plan approval:

```bash
opentax-guard apply --plan "$PRIVATE_PLAN" --approve "$APPROVED_PLAN_SHA256"
opentax-guard receipt --plan "$PRIVATE_PLAN"
```

Only the exact SHA-256 is accepted; apply refuses stale state, changed executables, malformed candidates, concurrent guard locks and consumed plans. A private workspace-global ledger prevents replay from copied artifact directories, even after a rollback. Fresh authorization requires a fresh prepare/plan ID, not deleting receipts or ledger records. It passes the **complete original fields object plus the authorized patch**, not the form-get envelope or patch alone, to OpenTax. It compares full stored state and CLI form listing after the write. No-op plans do not call update.

To reverse an authorized test perturbation, prepare a **new** plan from the current copied state with the original field value, then apply and verify it. Never reuse the first plan or reconstruct missing identity fields from memory. The independent evaluator must compare the complete final state with the original test snapshot.

## Outcomes

- `applied_verified`: requested whole-state transition verified; not tax correctness.
- `noop_verified`: before/candidate match; no update issued.
- `failed_unchanged`: operation failed; original state verified.
- `failed_rolled_back`: operation failed; original entry/whole state restored and verified.
- `recovery_required` or `in_progress`: outcome not established. Stop writes. Preserve plan, receipt and command logs for local review. The guard refuses every further prepare and apply in that workspace with `UNRESOLVED_APPLY` and names the plan hash.
- `accepted_unverified`: the owner kept the current state after review. Not success; nothing was verified.

Use validated receipt output for publication, not arbitrary model commentary. The reporter checks status/boolean coherence and the plan hash and discards arbitrary extra receipt fields. Private plan reads and raw model reports remain private workpapers; no general chat-client interception is installed.

A receipt is historical. Later edits can invalidate the current state; do not treat a receipt as perpetual approval. Apply exits 0 only for verified requested outcomes, 1 for operational failures and 2 for usage errors. Do not suppress a failing exit or translate rollback into success.

## Recovery limits

Rollback uses the complete original entry only when metadata and every non-target entry still match. Unrelated drift is preserved and blocks rollback. Process-group termination must be established before recovery; uncertain cleanup blocks rollback even when command-log persistence also fails. The raw upstream store has no transactional compare-and-swap: exclude unguarded concurrent writers. A crash can leave an `in_progress` receipt, which keeps the workspace refused until it is recovered. The lock itself is released once the guard and any upstream writer it started have exited; `WORKSPACE_BUSY` means one is still alive, so wait rather than delete the lock file. `STALE_LOCK_REQUIRES_RECOVERY` means an earlier guard version left a lock record: do not delete it or overwrite the live store on assumption; verify the process is stopped, inspect private evidence and get explicit recovery approval. Snapshot recovery is not an agent test pass.

To settle an unresolved plan, use the same plan and hash:

```bash
opentax-guard recover --plan "$PRIVATE_PLAN" --approve "$APPROVED_PLAN_SHA256"
```

- `recovery_settled`: read `outcome`. `applied_verified`/`noop_verified` mean the change is in place; `failed_unchanged`/`failed_rolled_back` mean it is not.
- `RESTORE_NOT_APPROVED`: only the target entry differs. The entry may hold a later edit. Only the owner may review `return.json` and choose `--restore STATE_SHA256`, which writes the original entry back and keeps a private copy of what it replaced.
- `UNRELATED_DRIFT`: something else changed or the entry is gone. The guard will not write. Only the owner may review `return.json` and choose `--accept-current STATE_SHA256`.
- `STATE_NOT_REVIEWED`: the state is not the one the owner reviewed. Ask for a new review; never recompute the hash yourself.
- `WORKSPACE_BUSY`: the interrupted writer is still alive. Wait.

Never pass `--restore` or `--accept-current` on your own judgment, and never edit or delete ledger records to clear the refusal.

The guard deliberately does not support add/delete, adding absent fields, legal classification, tax computations, exports, submission, payment or hooks. Unsupported work requires a separately reviewed path, not a direct-update bypass.
