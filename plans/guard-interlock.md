---
status: done
depends: [guard-lock-and-study-state]
specs:
  - specs/guarded-updates.md
  - specs/public-release.md
---
# Plan: Interlock and recovery after an unresolved apply

## Scope

A guard killed during an apply left an `in_progress` ledger record that nothing read, so the next plan could take a half-finished return as its baseline. The same held after `recovery_required`. This plan enforces the stop and adds the command that clears it, then rechecks the supported OpenTax versions against the changed guard.

Out of scope: adding or deleting entries, excluding raw upstream writers, resuming the paused study, installing or updating OpenTax, and publishing the result. Publication needs the owner's separate authorization under `specs/public-release.md`.

## Implements

- `specs/guarded-updates.md`: the Interlock and Recovery bullets, the `recover` exit contract and the extended live-copy rubric.

## Approach

1. `guard.py` checks every record in the consumption ledger straight after taking the workspace lock, in both `prepare` and `apply_plan`. Validation reuses `reporting.public_receipt`, bound to the hash in the record's file name.
2. `recover` shares plan loading, executable binding and the restore step with `apply_plan`.
3. `reporting.FLAGS` gains `accepted_unverified` with both flags false.
4. `scripts/live-guard-check` gains a case that kills a real guard process during a real update and one that interrupts a partial write.

The interlock covers the whole workspace, not one return. Existing ledger records hold no return identifier, and a stop that is too wide is safer than one that is too narrow.

## Validation

- [x] New interlock and recovery tests failed first: a new plan was accepted after an interrupted apply, after `recovery_required` and with a truncated ledger record.
- [x] `python3 -W error::ResourceWarning -m unittest discover -s tests`: 263 tests pass on macOS arm64. Ruff lint and format pass over the documented paths.
- [x] `live-guard-check` on a synthetic copy with OpenTax 2.7.0: 24 of 24.
- [x] `live-guard-check` on a synthetic copy with OpenTax 2.0.14: 24 of 24, so it stays supported. See `docs/evaluations/2026-12-24-guard-interlock.md`.
- [x] Independent agent review of the guard change: no critical or high finding. Its two medium findings are fixed and covered by tests that failed first; the live checks above ran after the fixes.

## Review findings

Fixed: `--restore` could overwrite a later edit without keeping a copy, and decided from a state read before an upstream call. It is now bound to the reviewed state's SHA-256, keeps the replaced bytes and re-reads immediately before writing. Also fixed: a refused prepare used up its artifact path, next-step hints pointed to `prepare` while it was refused, the README computed the approval hash inside the command, and the README's exit-code and rollback sentences did not cover `recover`.

Left as documented limits: a helper process that upstream starts without passing the lock descriptor on is not covered by the lock, and interrupting the command from the keyboard prints a Python traceback without private values.

## Risks / unknowns

- A workspace that already holds a `recovery_required` or `in_progress` record is refused after this change until the record is recovered.
- A record whose plan file or return no longer exists cannot be settled by the command. The workspace stays refused; that is deliberate and needs the owner.
- A state file that is no longer valid JSON cannot be classified. The owner restores the plan's private before-snapshot under separate approval, after which `recover` settles it as `failed_unchanged`, or accepts the current bytes.
- `--restore` and `--accept-current` can be misused to discard a good edit or wave a bad state through. Both are bound to exact reviewed bytes, and neither outcome reads as success of the requested change.
