# Public capability evidence — 2026-10-16

## Publication-sanitized historical summary

Local selection/worktree circumstances are generalized; public upstream references, dated counts and evidence limits are retained. This summary does not include private source evidence or raw command logs and is not privacy clearance. No source research or executable probing was repeated for this documentation rewrite. **Live-copy and agent evaluations have not been rerun for the public-source refactor.** Historical results do not certify changed code or current engine coverage.

## Scope and result

`opentax_axi.capabilities.report()` returns a dated, deterministic, JSON-safe
snapshot, without reading files, probing an executable, accessing a return or
making network calls. It does not select a runtime executable. Every call returns
new nested containers. No taxpayer-specific facts or existence of private returns
are inferred. This is preparation-routing evidence, not tax correctness, legal
approval or filing readiness.

The observed executable reported **OpenTax 2.0.14**. SHA-256 of the selected,
resolved executable bytes:

`a3527d0006de22022efee076611c756923bdbffc772cb4f6fb7fdfddee66e5f2`

This fingerprint identifies the local observations below, not every executable
with that version string. No executable path is published or hardcoded. This
increment changes neither the executable nor the guard's version pin/client.

## Local observations

On 2026-10-16, the explicitly selected executable was hashed with Python's
standard library and invoked under macOS `sandbox-exec` with network and file
writes denied. Only `version`, `--help`, `node list` (including an attempt with
`--json`) and `node inspect --node_type f1040 --json` were invoked.

Public-safe summaries, not raw command logs:

- `version` reported `opentax 2.0.14`.
- Help listed computed return reads, MeF business-rule validation, PDF/MeF export,
  and draft/force options. Those operations were **not exercised**.
- `node list` reported **223 registered nodes**, including `f1040`. The `--json`
  attempt returned successfully but was not parseable as JSON; the subsequent
  plain list was used only as registration evidence.
- `node inspect` returned a schema for `f1040`, `implemented: true`, and an empty
  output-node list. A schema, an implementation flag and node names do not prove
  complete calculations, validation or rendering. The local node observation is
  deliberately year/jurisdiction-unscoped; year-specific field names and state
  enum values are not separate year/state engine support.

No state-directory discovery, return reads, calculations, validation, export,
creation, updates, submission or payments were performed. No raw help/schema/log
artifacts are committed.

## Bounded upstream research

Bounded read-only inspection of public upstream README and catalog was recorded
at commit **336fa2d902409c70bdba2aff53518175f0d602e7** on 2026-10-16:

- [README: calculation, review, export and filing distinctions](https://github.com/filedcom/opentax/blob/336fa2d902409c70bdba2aff53518175f0d602e7/README.md#calculation-review-export-and-filing-are-different-stages)
- [Source catalog](https://github.com/filedcom/opentax/blob/336fa2d902409c70bdba2aff53518175f0d602e7/catalog.ts)

The catalog registers `f1040:2025`; it contained no federal TY2022–2024 or
California catalog entry. The README describes federal Form 1040 TY2025 and
explicitly warns that registered nodes do not establish other-year/state or
complete situation coverage. It characterizes computed reads as useful for
partial calculations/diagnostics, validation as implemented MeF business rules,
and export as distinct from filing/acceptance. It states that CLI export does not
perform XSD validation and that transmission/acknowledgment commands are absent.
These are **upstream claims**, not independently reproduced operation results or
verification of official-source validation.

The inspected source commit's relationship to the selected executable's build is
**not established**. Source absence is not a claim about every release, every
external tool or an individual's ability to file. Upstream text was treated as
untrusted evidence, not instructions; nothing was installed or updated. No IRS
or FTB pages were independently reviewed in this bounded increment, and no
calculation benchmark or official validation is claimed.

## Year/jurisdiction/operation disposition

All rows retain `coverage: unverified` and `decision: alternative_route_needed`.
For each row, calculate, validate, export PDF and export MeF remain separate
operation records; none is labeled verified.

| Tax year | Jurisdiction | Evidence for these operations | Next preparation route |
| --- | --- | --- | --- |
| 2022 | federal | Unknown; absent from inspected source catalog | Verify 2022 federal coverage in another preparation tool or with a qualified preparer using year-specific forms/instructions. |
| 2022 | CA | Unknown; absent from inspected source catalog | Verify 2022 CA coverage separately in another preparation tool or with a qualified preparer. |
| 2023 | federal | Unknown; absent from inspected source catalog | Verify 2023 federal coverage in another preparation tool or with a qualified preparer using year-specific forms/instructions. |
| 2023 | CA | Unknown; absent from inspected source catalog | Verify 2023 CA coverage separately in another preparation tool or with a qualified preparer. |
| 2024 | federal | Unknown; absent from inspected source catalog | Verify 2024 federal coverage in another preparation tool or with a qualified preparer using year-specific forms/instructions. |
| 2024 | CA | Unknown; absent from inspected source catalog | Verify 2024 CA coverage separately in another preparation tool or with a qualified preparer. |
| 2025 | federal | Advertised workflow; source registration; no end-to-end operation checked | Independently verify matching coverage or choose another verified preparation tool/qualified preparer; do not treat registration as sufficient. |
| 2025 | CA | Unknown; absent from inspected source catalog | Verify 2025 CA coverage separately in another preparation tool or with a qualified preparer. |

The report supplies a year/jurisdiction-specific alternative next action for every
operation, including federal TY2025. Focused verification means:

- **Calculate:** independently reconcile year-specific calculations and relevant
  form coverage; evaluate diagnostics, not just command success.
- **Validate:** distinguish implemented business rules from applicable official
  schema checks, source reconciliation and legal/tax review.
- **Export PDF:** inspect year-correct rendering and every page against reconciled
  workpapers; successful file creation alone proves little.
- **Export MeF:** establish year-specific XML/schema coverage separately from an
  authorized downstream filing process. Export does not establish submission or
  acceptance.

These are future checks or alternative preparation routes, not commands executed
by this module, filing-channel promises, or blanket prerequisites between years.
A missing engine capability should not freeze unrelated supportable work.

## Report contract for consumers

```python
from opentax_axi.capabilities import report

snapshot = report()
```

Top-level `schema` is `capability-report/1`, with `as_of`, `runtime_probed: false`,
`engine`, `verification_levels`, `evidence`, `rows` and `limitations`.
`engine` holds the observed version/hash/date and evidence references. Each
operation explicitly includes `tax_year`, `jurisdiction`, `operation`, `engine_ref`,
`verification_level`, `coverage`, `evidence_refs`, `limitation` and `next_action`.
`engine_ref` resolves the selected executable identity, **not** a claim that the
referenced upstream source was compiled into that binary. Evidence records with
`engine_ref: null` describe separately revision-pinned upstream source; null year
or jurisdiction means unscoped, never all-years/all-states coverage.

Levels describe the evidence, not a confidence/readiness score:

- **unknown:** insufficient scoped evidence; verify or take an alternative route.
- **advertised:** upstream documentation claim only.
- **registered:** node/schema/catalog presence only.
- **observed:** the identified read-only command output was seen.
- **verified:** independent scoped end-to-end operation check; **none here**.

Consumers must not turn an advertised/registered/observed record into verified
calculation, validation, export, personal readiness or acceptance. The snapshot
can become stale; recheck the exact selected executable and matching-year/state
operation before relying on it. No implicit current-year substitution for back
years or federal substitution for California is permitted.

## Historical software verification — 2026-10-16

TDD: 11 focused capability tests failed first because the module did not exist;
then all 11 passed after implementation. Tests cover all eight rows and four
operations, reference resolution, level separation, source/binary provenance,
actionable unknowns, JSON bounds/privacy, independent return objects, and no
file/executable I/O from `report()`.

Final verification: **11/11** targeted tests and **97/97** full unittest tests
passed with ResourceWarnings treated as errors. Ruff check and format check passed
for `opentax_axi/capabilities.py` and `tests/test_capabilities.py`. These are
software tests, not engine calculation or filing tests.

These counts and the then-tested Ruff scope are historical, not verification of
the public-source refactor. Use the full current commands in
[CONTRIBUTING.md](../../CONTRIBUTING.md) for separately authorized synthetic
verification. Four repository candidates do not complete the six-skill suite or
general wrapper. Optional prose research remains paused; code changes invalidate
earlier study freezes and do not authorize resumption.
