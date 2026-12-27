# Filing-first local workflow

## Objective and boundary

Help prepare supportable current and back-tax returns with best-achievable correctness, not endless model evaluation. This increment implements a private filing matrix, evidence-backed capability distinctions, draft/package review and practical next actions. It does not implement tax calculations, approve uncertain tax positions, create/update returns, submit, sign or pay. Unsupported engine coverage means an alternative preparation route or focused professional review may be needed—not that the user cannot file.

The candidate roadmap names federal/California TY2022–TY2025. Represent all eight combinations as unknown initially; do not infer a taxpayer's residence, filing status, prior filing, eligibility or amendments. Authoritative private controls remain the source of truth. A matrix is a derived read-only preparation view, not a competing tax-input ledger.

## Matrix contract (Agent A)

`opentax_axi.filing_matrix.assess(matrix)` validates and returns a new assessment. `empty_matrix()` returns eight rows (2022–2025 × federal/CA). `validate_matrix(matrix)` returns the validated input without mutation or raises ValueError with a fixed nonprivate code.

Input object exact top-level keys: `schema` = `filing-matrix/1`, `rows` = list. A row has exact keys:
- `tax_year`: integer 2022–2025, bool forbidden.
- `jurisdiction`: `federal` or `CA`.
- `filing_state`: `unknown`, `not_started`, `in_progress`, `filed`, `amended`.
- `status_evidence_refs`: list of source-reference strings; no implied acceptance.
- `checks`: exact keys `sources`, `calculations`, `package`; each value `unknown`, `pass` or `fail`. These record sourced checks, not engine-derived tax correctness.
- `issues`: list of issue objects below.
- `dependencies`: list of row keys such as `2023:federal`, explicitly identified basis/carryover dependencies only. Reject absent references, duplicates and cycles. Prior years are not blanket prerequisites.

Issue exact keys: `id`, `category`, `status`, `classification_reviewed`, `reason`, `evidence_refs`, `next_action`. ID is a short ASCII identifier unique within a row. Category is `required_fact`, `material_amount`, `material_treatment`, `capability`, `review` or `nonmaterial`. Status is `open`, `resolved` or `not_applicable`. `classification_reviewed` is an exact boolean. Reason/next_action are bounded nonempty strings; evidence_refs are bounded string lists. Resolved/not-applicable issues require evidence. An open nonmaterial issue can be a documented residual only with reviewed classification, a reason, evidence and next action; otherwise it needs classification and is not silently waived. No automatic monetary materiality cutoff or inferred legal permission to estimate.

Assessment exact top-level keys: `schema` = `filing-assessment/1`, `rows`, `counts`. Each output row contains `key`, `tax_year`, `jurisdiction`, `filing_state`, `decision`, `next_actions`, `blocking_issue_ids`, `residual_issue_ids`, `dependencies`, `checks`. Decisions: `confirm_filing_status`, `reported_filed`, `reported_amended`, `needs_classification`, `blocked_on_evidence`, `professional_review_needed`, `alternative_route_needed`, `continue_preparation`, `review_candidate`. Counts map decision names to integers.

File/amend status is reported, not independently established or accepted. Unknown status is confirmed before choosing original versus amended workflow. Open required/material issues block evidence closure. Review issues route to focused review. Capability gaps route to an alternative verified preparation method. All three checks must pass and no material/classification/dependency blocker may remain for `review_candidate`; that is not ready-to-file authorization. Dependencies without a review-candidate/reported-filed/reported-amended assessment remain unresolved and are surfaced, never used to calculate carryovers. Multiple blockers stay visible even where one decision is primary. Return no tax-law advice beyond supplied next actions.

## Capability contract (Agent B)

Create `opentax_axi.capabilities` with `report()` returning public-safe engine evidence and eight year/jurisdiction rows. Keep `client.py`, guard version pin and installed executable unchanged. Read-only public upstream research and taxpayer-free version/node/help commands are allowed. No production return reads, network uploads, updates or upstream writes.

Identity includes explicitly selected/pinned executable version/hash when observed, tax year, jurisdiction, operation, evidence reference and verification level. Distinguish advertised, registered, observed and verified; node names or README claims are not end-to-end tax coverage. Preserve federal/state/year separation. No state support by federal implication; no current-year rules for past years. Unknown/unsupported cases have an actionable `alternative_route_needed` explanation, not fabricated support. Include a bounded public-safe evidence record with dates/sources and limitations. Public research may be stale; do not claim the eight private returns are ready or even exist.

## Validation and package contract (Agent C)

Create `opentax_axi.package_review` with `capture(root, files, context)` and `verify(root, manifest, context)`. Root/files are explicit local paths; context binds an opaque return_ref, tax_year and jurisdiction. Hash exact selected regular files, relative paths, byte sizes and context; reject traversal, symlinks/hardlinks/nonregular files, duplicates, missing/changed files and context mismatches. Read/hash only; no exports or writes into the selected root. Bound file/input counts and byte sizes; stream large-file hashing. Returned manifests are private artifacts, never tax-law approval, current-state certification or transmission evidence. `verify` returns a boolean or fixed-code ValueError, not raw path/error text. No automatic approval.

Add candidate `opentax-validation-axi` and `opentax-package-review-axi` guides distinguishing source reconciliation, schema, calculations, year/state capability, rendering, package hashes, professional review, exact-package approval, submission authorization and actual acceptance. Unknowns are not zero. No global installation.

## Convergence and observation (controller)

After isolated components pass, integrate a read-only `scripts/filing-workflow` entrypoint and private local dashboard. Present years, decisions, material blockers, documented residuals and next actions. Do not forward taxpayer prose/paths to shared logs. Capability coverage is not personal filing readiness. Keep arbitrary private file contents local, disallow artifacts in production/code, preserve existing guard tests. A public-safe team observer shows role/status/test counts only. A failed command reports the fixed nonprivate code of the matrix, package or private-file contract that refused it, so a changed package is distinguishable from an unreadable one; only untyped local failures collapse to `FILING_WORKFLOW_CHECK_FAILED`. No supplied value, path or raw exception text is emitted. Parent controller handles real private data separately; implementation agents get generic fixtures only.

## Stopping rule

Stop adding tooling or research when it is unlikely to change the filing decision, material figures or required treatment. Escalate specific consequential uncertainty instead of freezing unrelated ready work. No raw-prose A target is prerequisite to useful filing support. No automatic filing, executable upgrade, hook or skill replacement.
