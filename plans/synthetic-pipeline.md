---
status: done
depends: [guard-lock-and-study-state]
specs:
  - specs/synthetic-pipeline.md
  - specs/guarded-updates.md
---
# Plan: Synthetic household pipeline and OpenTax 2.7.0 support

## Scope

A deterministic generator for two illustrative households, a pipeline that seeds them into a workspace it creates and runs the guard, package review and filing queue over them, and support for OpenTax 2.7.0 backed by a live-copy check on synthetic data.

Out of scope: tax calculation or checking, state returns, other tax years, joint filers and dependents, PDF export, model inference, and any operation on an existing workspace.

## Implements

- `specs/synthetic-pipeline.md`: dataset, run stages, matrix derivation, artifacts and output.
- `specs/guarded-updates.md`: a version is supported only while a live-copy check of it is recorded; 2.7.0 added.

## Approach

1. `opentax_axi/synthetic.py`: pure generation. Calibrated amounts and their sources live in `BASIS`.
2. `Client.call` takes explicit writable paths. `SeedClient` adds return creation, entry addition, computed read, validation and draft export for the pipeline only.
3. `opentax_axi/synthetic_pipeline.py`: stages as one generator per household so a failure is attributed to the stage that raised it; the queue is always built from recorded outcomes.
4. `opentax_axi/synthetic_cli.py` and `scripts/synthetic-pipeline`: `generate` and `run`.
5. `SUPPORTED_VERSIONS` replaces the single pinned version.

## Validation

- [x] Generator and orchestration tests pass against a local store fixture, including a seed that loses a field, a guard refusal, and refused output locations.
- [x] `python3 -W error::ResourceWarning -m unittest discover -s tests`: 241 tests pass on macOS arm64.
- [x] Ruff lint and format pass over the documented paths, now including `scripts/synthetic-pipeline`.
- [x] A real run against OpenTax 2.7.0 reported `synthetic_run_verified` for both households.
- [x] `live-guard-check` on a copy of the synthetic wage-earner return: 22 of 22, source unchanged.
- [x] `prose-study init` and `collect` on the same return froze 24 packets without calling a model.
- [ ] Any check of tax correctness. Not attempted: see Risks.

Evidence summary: `docs/evaluations/2026-12-15-synthetic-verification.md`.

## Risks / unknowns

- The pipeline tests were written after the pipeline code, not before it. They were not observed failing first.
- Nothing compares upstream's computed figures with an independent calculation. A verified run means the tools agreed with each other about stored state, not that any tax amount is right.
- Support for 2.0.14 was not rerun under this plan. It was checked later; see `docs/evaluations/2026-12-24-guard-interlock.md`.
- The business profile uses tax year 2022 means in a tax year 2025 return. The dataset states this; it is still a mismatch of periods.
- Upstream can update itself. A new version is refused until it has its own recorded check.
- The executable that was checked is identified only by its hash; its build provenance is unknown.

## Notes

Upstream validation rejects both synthetic returns under identity and signature rules. The pipeline reports the count and the queue records it as an open required fact. Draft export overrides those rules so that a file exists to fingerprint.

Local closeout only: no commit, remote or PR was made under this plan.

## Follow-ups

Tracked as: an independent calculation check for the two archetypes; further archetypes (joint filers, dependents, state return); and the prose-study inference phases on the synthetic return once a local model endpoint is approved.
