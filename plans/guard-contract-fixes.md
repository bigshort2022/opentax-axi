---
status: done
depends: []
specs:
  - specs/guarded-updates.md
  - specs/filing-first.md
---
# Plan: Close four contract defects found in code review

## Scope

Fix four defects found by reading the code: type-changing scalar patches, number comparison by spelling, refusal of the system `/tmp` alias, and collapsed filing-workflow error codes. Synthetic tests only.

Out of scope: parsing the upstream node schema, the supported-version pin, the cooperative lock, prose-study status handling, and any live-copy or taxpayer operation. No install, upgrade, commit or publication.

## Implements

- `specs/guarded-updates.md`: a scalar patch keeps the stored JSON type and a stored null is not replaced; numbers compare by value; only root-installed symlink components in a root-owned, non-shared directory are followed.
- `specs/filing-first.md`: a failed `filing-workflow` command reports the fixed code of the contract that refused it.

## Approach

1. Add failing synthetic tests for each defect and observe them fail for the stated reason.
2. `contracts.py`: refuse scalar kind changes and null replacement in `candidate_fields`, so prepare and plan reconstruction at apply both enforce it; collapse integral floats to integers when parsing, so every compared value shares one spelling.
3. `storage.py`: replace the `absolute() != resolve()` test in `regular_bytes` and `private_directory` with one component walk that returns the canonical path.
4. `PublicCodeError(ValueError)` marks fixed codes in `filing_matrix`, `package_review` and `filing_cli`; the command adapter emits those and `GuardError` codes, and keeps `FILING_WORKFLOW_CHECK_FAILED` for untyped failures.

## Validation

- [x] New tests failed before the change: 12 failures and 3 errors, one of them a mistake in the new scalar test that was then corrected.
- [x] `python3 -W error::ResourceWarning -m unittest discover -s tests`: 207 tests pass, none skipped, on macOS arm64.
- [x] `ruff check` and `ruff format --check` over the documented paths pass with ruff 0.14.11.
- [x] `filing-workflow template` and `queue` succeed through an unresolved `/tmp` path.
- [ ] Live-copy guard checks against OpenTax 2.0.14. Not run: see Risks.

## Risks / unknowns

- The upstream claim behind the number fix—that the store rewrites `50000.0` as `50000`—is inferred from upstream being JavaScript. It was not observed under this plan; it was observed later, see `docs/evaluations/2026-12-15-synthetic-verification.md`. The guard-side defect (a respelled number planned as a change) was observed in a failing test.
- No live-copy check was run under this plan. Both supported versions were checked later; see `docs/evaluations/2026-12-24-guard-interlock.md`.
- The schema is still not parsed. On 2.7.0 `node inspect --json` returns display text lines with truncated enumerations; that format was not observed on the supported 2.0.14. The stored value is therefore the only type authority, and a stored null cannot be filled through the guard.
- A matrix or manifest file may now spell an integer as `2025.0`; the Python API still rejects a float.
- Changing code invalidates earlier prose-study freezes. The study stays paused.

## Notes

`trusted_path` requires the directory holding a followed link to be root-owned and not group/other-writable, because a root-owned link can be hard-linked into a shared directory.

Local closeout only: no commit, remote or PR was made under this plan.

## Follow-ups

Tracked as: schema-backed type validation. The supported-version pin was settled by the later live-copy records.
