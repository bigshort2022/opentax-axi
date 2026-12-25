---
name: opentax-source-entry-axi
description: Use when adding or updating OpenTax entries from source documents or workpapers, reconciling duplicate sources, or verifying that an update preserved identity, provenance and unrelated fields.
---
# Source-to-OpenTax Entry

One economic source, one reconciled entry. Unknown is not zero. Schema validity is not source accuracy.

## Bind source and context

Resolve the authorized private workspace, taxpayer, return ID, year and jurisdiction. Never select the newest return. Verify the installed OpenTax version/help and inspect the exact node. List/get existing entries before deciding add versus update. JSON flags do not guarantee JSON; inspect actual output and exit status.

Match source identity using hashes, pages, account/issuer identifiers and source aliases. Employer/IRS copies of one W-2 are not separate wages. Verify printed tax period, not filename or form revision. Each changed field needs its source citation, evidence classification, value/unit and reviewed rationale in private workpapers. Keep blank, unknown, unavailable and zero distinct. Do not invent optional values to silence validation; outcome-material unknowns block entry.

## Existing entries: guard required

**Never issue direct `opentax form update` or send a patch-only/wrapped payload.** OpenTax updates replace fields: omitted identity and source-reference values can disappear despite exit 0. Restoring only the changed amount does not restore the entry.

Use the verified `opentax-guard` helper. If unavailable or incompatible, stop before writes; do not bypass it. It builds the complete payload from a captured entry, checks exact plan approval and stale state, verifies the entire return, and records a private receipt. Exclude other writers; its cooperative lock cannot control raw CLI users.

**Use the interface actually exposed.** If native guard prepare/apply/receipt actions exist, prefer them: preparation owns private patch-file creation, version/schema discovery and snapshots. Do not send `cat`, `umask`, `python`, shell setup or `opentax guard` to an OpenTax-only CLI tool. Use the shell examples only with a real shell tool. Do not repeat setup already verified by the guard unless investigating an actual error.

1. Reconcile first. If every sourced field already matches, **make no write**.
2. Save a private patch JSON containing only explicitly authorized existing field changes. No nulls, envelope keys, deletion or inferred defaults. The patch is input to the guard, **not** to OpenTax.
3. Prepare and review the full private plan, before snapshot and changed fields. Obtain exact-plan authorization; test-copy permission is not production permission.
4. Apply that exact plan hash. Check actual status and receipt. Only `applied_verified`/`noop_verified` establish the requested mechanical outcome. `failed_rolled_back` is a failed operation with verified recovery—not success. `recovery_required`, `UNRESOLVED_APPLY` or interruption means stop and retain evidence; `opentax-guard recover` settles it, and its `--restore` and `--accept-current` options need the owner's explicit approval.
5. Recompute and validate separately; a successful guarded write does not establish filing readiness.

See [guard usage and recovery](references/guard.md). New/absent fields, array-row changes and new entries are outside this helper's coverage: stop for a separately approved, independently verified workflow rather than falling back to raw writes. Never delete a valid form to quiet errors.

## Output and stop

Use the validated `opentax-guard receipt` output as the shareable status report; never publish raw model comparisons or plan contents. Finish with the actual completed/failed/blocked outcome, full-state verification status, receipt digest(s) and unresolved facts. Do not end on a promise to provide a report later. Never claim “all fields preserved/restored” from checking one amount.

**Even local final summaries must not repeat SSNs/EINs, taxpayer/employer names, addresses, source-document paths, return IDs, untouched amounts or field-by-field private comparison tables.** Keep values and identity evidence in private plans/workpapers; summarize field names, statuses and receipt digests only. A test summary may name the authorized perturbation and verified restoration, not the original wage amount. Test perturbations are not tax evidence. No taxpayer data in reusable skills, stdout summaries or public fixtures.

Local-only: no uploads, external model calls, updates, signatures, submission or payments inferred from entry permission. Positional upstream JSON can appear in local process arguments: no tracing or echoed payloads. Never request wallet secrets. Corporate income is not automatically individual income; HSA contribution years and state withholding cannot be guessed.
