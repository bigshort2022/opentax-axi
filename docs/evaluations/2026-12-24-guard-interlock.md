# Guard interlock and version recheck, 2026-12-24

Public-safe summary of live checks run on one macOS arm64 workstation after the change described in `plans/guard-interlock.md`. Every return was created by `scripts/synthetic-pipeline`; no taxpayer workspace was read, copied or written. Raw logs, plans and run directories stay private and outside this checkout.

## Executables

| Version | SHA-256 | Provenance |
| --- | --- | --- |
| 2.7.0 | `667d756121b32505e9d8ac70491bbf6acc3c3177b61d419491e6583e322b42cb` | Not established; same bytes as the 2026-12-15 check |
| 2.0.14 | `a3527d0006de22022efee076611c756923bdbffc772cb4f6fb7fdfddee66e5f2` | Equals the digest upstream publishes for the macOS arm64 asset of its [v2.0.14 release](https://github.com/filedcom/opentax/releases/tag/v2.0.14), and the 2026-10-16 record |

Both executables were selected explicitly. Nothing was downloaded, installed or updated for these checks.

## Results

| Check | 2.7.0 | 2.0.14 |
| --- | --- | --- |
| `live-guard-check`, source state unchanged | 24 of 24 | 24 of 24 |
| Pipeline guard stages: correction, then repeat | `applied_verified`, `noop_verified` | `applied_verified`, `noop_verified` |
| Full `synthetic-pipeline run` | `synthetic_run_verified` | `synthetic_run_incomplete`: stops at `compute` |

Two live cases are new, and `unrelated-drift-preserved` now also covers recovery:

- **Killed guard.** The guard process was sent `SIGKILL` after the real executable had written. While the writer survived, prepare and recover were refused with `WORKSPACE_BUSY`. Once it was gone, prepare was refused with `UNRESOLVED_APPLY`. `recover` found the complete change in place and settled it without writing.
- **Interrupted partial write.** An apply was interrupted after a real write that dropped a field. `recover` refused with `RESTORE_NOT_APPROVED`; with `--restore` and the hash of the reviewed state it put the whole original return back.
- **Unrelated drift.** `recover --restore` refused with `UNRELATED_DRIFT` and changed nothing. Accepting the exact current bytes settled the plan as `accepted_unverified`.

## 2.0.14 and the pipeline

The computed-return output of 2.0.14 has no `complete` or `failedNodes` field, so the pipeline cannot establish that the calculation finished and refuses. That is a limit of the synthetic pipeline with that version, not of the guard.

## Review

An independent agent reviewed the change against the contract, using synthetic data and injected interruptions. It reported no critical or high finding, two medium and six low. Both medium findings concerned `recover --restore` and were fixed before the results above were recorded. The plan lists what was fixed and what remains a documented limit. This was an agent review, not a human security audit.

## Not established

- Tax correctness of any figure.
- Behaviour on a real workspace, or with entry types other than those the synthetic households contain.
- Loss of power or a kernel crash. The interruption cases kill processes only.
- Any upstream version other than the two above.
