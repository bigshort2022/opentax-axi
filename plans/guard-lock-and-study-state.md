---
status: done
depends: [guard-contract-fixes]
specs:
  - specs/guarded-updates.md
  - specs/prose-trust.md
---
# Plan: Lock liveness, apply retry and truthful study state

## Scope

Four defects from code review: a killed guard left a lock that blocked the workspace until manual removal; an apply refused before reserving its approval could never be retried; the prose study marked itself blocked on any error yet nothing honoured that state; and its pending-review counter ignored imported reviews.

Out of scope: an interlock that stops new plans after an interrupted apply, a recovery command, and resuming the paused study.

## Implements

- `specs/guarded-updates.md`: a kernel advisory lock held by the guard and inherited by the upstream update process; a refused apply that reserved nothing is retryable.
- `specs/prose-trust.md`: refusals leave a run usable and report their own code; a blocked run is terminal and keeps its phase; pending reviews count completed episodes without an imported review.

## Approach

1. `workspace_lock` takes `flock` on a lock file that is never removed and yields its descriptor. `Client.update` passes it to the upstream process through `run_bounded(keep_fds=...)`. A non-empty lock file from the earlier implementation is refused with `STALE_LOCK_REQUIRES_RECOVERY`.
2. `Client` reuses an existing private log directory and numbers its logs after the ones already there.
3. `prose_study.Refused` marks operator errors; the command adapter reports its code and changes nothing. A gate refuses collection, inference, guidance freeze and review import on a blocked run.
4. `progress` counts reviews from the run's `reviews` directory; `import_reviews` refreshes status and observer.

## Validation

- [x] New tests failed first: a lock left by a `SIGKILL`ed holder raised `WORKSPACE_BUSY`; a second `Client` on the same log directory raised `FileExistsError`; the prose cases reported `STUDY_FAILED`, phase `baseline` and one pending review where the fixed behaviour was expected.
- [x] `python3 -W error::ResourceWarning -m unittest discover -s tests`: 241 tests pass on macOS arm64.
- [x] Ruff lint and format pass over the documented paths.
- [x] `live-guard-check` on a synthetic copy against OpenTax 2.7.0: 22 of 22, including the cooperative-lock case now holding a real lock. See `docs/evaluations/2026-12-15-synthetic-verification.md`.

## Risks / unknowns

- A crash during apply no longer leaves a lock behind. The `in_progress` receipt and ledger record remain, and a new plan can be prepared without anyone having looked at them. Earlier, a hard kill blocked the workspace by accident; a `recovery_required` outcome never did. Closed by `plans/guard-interlock.md`.
- `flock` semantics on network filesystems were not examined.
- `AGENTS.md` still speaks of stale locks. That now applies only to lock files written by the earlier implementation.

## Notes

The lock file stays in the workspace state directory after use. Removing it on release would let a new guard lock a fresh file while a surviving writer still held the old one.

The prose changes were made by a delegated agent against a written brief and reviewed by diff. Local closeout only: no commit, remote or PR was made under this plan.

## Follow-ups

None open. Refusing new plans after an unresolved apply, and the command that clears it, were delivered by `plans/guard-interlock.md`.
