# Agent guide

Read `specs/guarded-updates.md` before changing behavior. `plans/` records bounded work against specs; update the spec first and keep validation evidence honest.

## Non-negotiable boundaries

- No taxpayer data, live return fixtures, raw CLI logs, identifiers or private artifact paths in this repository.
- Publish only the validated receipt reporter, not raw model narratives or plan contents.
- Live tests always use new private copies outside both production documents and code. Never mutate the source workspace or infer filing/payment/submission permission.
- Existing-entry writes go through the complete-payload guard. Do not reintroduce raw-update or patch-only fallback paths.
- Preserve full-state verification, workspace-global single-use approvals and typed recovery eligibility. Rollback is failure recovery, not requested-change success.
- Uncertain process cleanup or unrelated drift means stop; never race a surviving writer or overwrite unrelated work.
- The upstream store lacks transactional CAS. Require exclusive writers; support only verified versions/platforms and fail closed elsewhere.
- Do not delete active workspace approval ledgers or stale locks on assumption. Inspect evidence and obtain recovery authorization.

## Verification

```bash
python3 -W error::ResourceWarning -m unittest discover -s tests -v
ruff check opentax_axi tests scripts/opentax-guard scripts/live-guard-check scripts/filing-workflow scripts/prose-study scripts/synthetic-pipeline
ruff format --check opentax_axi tests scripts/opentax-guard scripts/live-guard-check scripts/filing-workflow scripts/prose-study scripts/synthetic-pipeline
```

Ruff/coverage are optional development tools, not runtime dependencies. `scripts/live-guard-check --help` documents opt-in live-copy tests. Keep their evidence outside this checkout. Do not install/update tools or publish automatically.

A grade applies only to evidence-backed scope. The broader six-skill suite and general AXI wrapper remain unfinished; do not imply otherwise or equate mechanical success with filing readiness.
