---
name: opentax-filing-captain-axi
description: Use to coordinate supportable current/back-tax preparation with a read-only filing matrix, focused blockers, verified preparation routes and exact-package review, without filing authorization.
---
# Filing captain

Advance useful preparation, not a benchmark grade. This captain does not calculate tax, infer facts, approve tax positions, mutate original returns, sign, submit or pay. No installation, executable upgrades or implicit permissions.

## Bind the authoritative controls

Use the user's existing authorized private control register, source index and reviewed workpapers as the source of truth. Bind the selected return reference, year and jurisdiction explicitly; never select the newest return. Ask for the specific missing control rather than creating a competing input ledger or repeatedly scanning a source inbox. Keep taxpayer data, references, paths, matrix contents and supplied next actions private; no raw artifacts or model prose in public logs.

`opentax_axi.filing_matrix.empty_matrix()` starts eight **unknown** combinations: TY2022–2025 × federal/CA. These candidates do not establish that any return exists, is required, is original/amended, or belongs to a resident. `validate_matrix(matrix)` returns the same validated input or a fixed-code ValueError. `assess(matrix)` returns a detached preparation view, not tax-law advice. Preserve authoritative controls; never write derived decisions back as tax facts.

## Make one bounded preparation pass

1. Confirm filing status and its source before choosing original versus amended work. `reported_filed`/`reported_amended` are reports, not proof of correctness, submission or acceptance. Resolve unknown status explicitly.
2. Record sourced `sources`, `calculations` and `package` checks separately. Schema validity, engine success, calculated output and a file hash do not establish source accuracy or tax correctness. Unknown, unavailable, blank and zero remain distinct.
3. Identify required facts and material amount/treatment issues with evidence, reason and a concrete next action. No monetary cutoff, guessed values or presumed legal permission to estimate. Request focused professional review of consequential uncertainty.
4. Check engine evidence for the **specific year, jurisdiction and operation**. Advertised/registered nodes are not verified end-to-end coverage. Unsupported or unknown coverage routes to an alternative verified preparation method or focused professional review; it does not mean the person cannot file. Never substitute current-year rules or infer CA support from federal support.
5. Add only explicitly identified basis/carryover dependencies using row keys such as `2023:federal`. No blanket prior-year prerequisite. Missing/cyclic dependencies are input errors. A reported filed/amended dependency is insufficient: source and calculation checks must cover the dependency, blocking issues must be closed and its own dependencies satisfied. The module conservatively blocks all open non-residual issues, including review/capability gaps. An old package check alone neither establishes nor disproves carryover correctness; do not calculate transferred amounts here.
6. Close resolved/not-applicable issues only with evidence. Open `nonmaterial` issues are residuals only with reviewed classification, evidence, reason and next action. Otherwise they require classification; never silently waive them. Keep every blocker ID and documented residual visible even if another issue determines the primary decision.

Decisions prioritize unknown/reported status, classification, required/material/dependency blockers, professional review, alternative route, failed checks, incomplete checks, then `review_candidate`. Report all blockers, not just the primary label. Work on unrelated unblocked rows in parallel.

## Review the exact package, then separate authorization

All three checks must pass with no remaining issue/dependency blockers for `review_candidate`. That means **review candidate**, never ready to file. Review source reconciliation, year/state capability, calculations and rendering independently, with focused professional review where required.

Use `opentax-package-review-axi` to capture and verify the exact selected package and bound return/year/jurisdiction context. Obtain approval for that exact package; changed bytes or context require fresh review. Hashes are not tax approval or current-state certification. Submission/signature/payment require separate explicit authorization and a separately verified workflow; actual transmission and acceptance need independent evidence. Entry or package-review permission is not submission permission. Any separately authorized existing-entry update must use the existing complete-payload guard and source-entry controls; this captain makes no writes.

Stop research when another scan is unlikely to change the decision, material figures or required treatment. Finish with the bounded next action, responsible reviewer/route and unresolved controls, not an endless tooling plan. Escalate the specific consequential uncertainty without freezing unrelated work.

Generic, taxpayer-free initialization only:

```python
from opentax_axi.filing_matrix import assess, empty_matrix

view = assess(empty_matrix())
assert view["counts"]["confirm_filing_status"] == 8
# No taxpayer facts, calculations, return changes or filing approval result.
```
