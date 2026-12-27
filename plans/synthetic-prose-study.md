---
status: done
depends: [synthetic-pipeline]
specs:
  - specs/prose-trust.md
  - specs/synthetic-pipeline.md
---
# Plan: Prose-study inference on the synthetic wage-earner return

## Scope

One complete prose-study run (collection, 12 baseline, guidance freeze, 12 paired development, 12 holdout attempts) against the synthetic wage-earner return, using a local MLX model served on loopback. Record the authorization rule for synthetic runs in the spec and stop describing the study as unconditionally paused.

Out of scope: any workspace holding taxpayer data, human review judgments, a trust claim, code changes to the study, a second model, and retries of failed attempts.

## Implements

- `specs/prose-trust.md`: authorization for synthetic runs; study phases 1–5 on synthetic evidence. Phase 6 (independent human review) is left pending.

## Approach

1. Spec and documentation: add the authorization section; reword "paused" where it was stated without the taxpayer-data condition.
2. Commit, so the code manifest frozen at `init` matches a recorded revision.
3. Serve one cached MLX model on `127.0.0.1` with thinking disabled and the hub offline. Stop it afterwards.
4. `init` a new run, `collect`, run `baseline`, write candidate guidance from baseline responses only, `freeze`, run `development`, run `holdout`.
5. Summarize counts and fixed codes in a dated evaluation. Raw responses stay private.

## Validation

- [x] Full unit suite and Ruff pass before the run: 241 tests, lint and format clean.
- [x] 36 of 36 planned attempts accounted for by phase; none incomplete.
- [x] Source workspace manifest unchanged across collection.
- [x] Holdout responses not read at any point; guidance frozen before the development phase.
- [x] Local server stopped after the run.
- [ ] Independent human reviews imported. Not attempted: outside this plan.

## Risks / unknowns

- One small quantized model, one synthetic return, 36 correlated attempts: descriptive only.
- The operator that wrote the candidate guidance is a hosted assistant that read baseline responses. That is permitted only because the evidence is synthetic.
- A model that ignores the disabled-thinking template argument can exhaust the 512-token bound; such attempts are recorded as incomplete, not retried.

## Notes

Evidence summary: `docs/evaluations/2026-12-16-synthetic-prose-study.md`. The run used `mlx-community/Qwen3.5-9B-MLX-4bit`.

The inference client now binds its socket to IPv4 loopback. This is the stricter reading of "loopback-only". It landed before `init`, so the frozen code manifest includes it.

The run's configuration records the server alias `default_model`, not the model name.

Local closeout only: no remote or PR was made under this plan.

## Follow-ups

Tracked as: independent human review of the 36 episodes; recording the served model's name in the run configuration instead of an alias.
