# Guarded existing-entry updates

## Scope

A local, zero-dependency Python guard prepares and applies updates to existing OpenTax entries. It prevents the replacement-payload field-loss observed in live testing. Add/delete/export/submission/payment, tax-fact inference and a general AXI wrapper are excluded. CLI compatibility initially targets the observed OpenTax 2.0.14 file store and is checked before writes.

## Contract

- Explicit workspace, installed executable, return ID and entry ID; no ambient/newest selection. Reject unsafe identifiers and symlinked state paths.
- Prepare reads the full return state, full entry list and exact node schema; requires stable state during discovery. Patch is a nonempty JSON object of existing field names with no deletion, envelope keys, NaN, infinity or duplicate JSON keys. Build candidate by patching the complete original fields object. Object patches merge recursively while preserving sibling facts and prohibiting new keys. Array edits and scalar/container shape changes require a separately reviewed workflow; identical arrays may pass as no-ops.
- A uniquely identified plan binds workspace, executable SHA-256/version, complete before state, complete forms, original entry, patch and candidate. Both prepare and apply refuse artifact creation inside the guard code tree, including copied unconsumed plans. Refuse state workspaces inside that code tree before locks, ledgers or other writes. Write private, exclusive-create artifacts (0700 directory, 0600 files); no raw taxpayer payloads on stdout or in public logs. Reject non-private plan files, symlinks and unbounded inputs.
- Apply requires the exact plan SHA-256 as explicit approval. Revalidate the plan by reconstructing it, not trusting embedded candidate fields. Reject changed executable, unsupported version, changed original state, altered workspace/return identity, reused plans, or overlapping cooperative writers before mutation. A private workspace-global consumption ledger binds approval hashes across copied/moved artifact directories. Reserve it durably before any write; a fresh prepare creates a fresh plan ID/hash for a genuinely new authorization.
- Use positional JSON of the complete fields object, never the form-get envelope or a patch-only object. Perform one write and verify exact expected full return state and full entry list. No-op patches perform no update.
- Store a private before-snapshot, raw command logs and outcome receipt. A mutation command's exit 0 alone never means success. Timeouts and malformed readback are failures. Ingest bounded stdout/stderr streams and terminate the owned subprocess group on overflow/timeout or surviving descendants. If cleanup is uncertain, prohibit automatic rollback and report recovery_required. Report only verified results.
- On a failed write or failed readback, attempt full-original-entry rollback only when current state can be parsed and all non-target inputs and metadata still match the baseline. Verify the entire original return afterward. Otherwise stop with recovery_required; never overwrite unrelated changes to make tests pass. Receipt records applied_verified, noop_verified, failed_rolled_back, failed_unchanged or recovery_required. Never label rollback as a successful requested change.
- A cooperative filesystem lock serializes guard applies. Upstream raw CLI writers do not honor it: users must exclude concurrent unguarded writers. The upstream store lacks transactional compare-and-swap; this limitation is explicit, not an atomicity claim.
- No shell invocation, automatic updates, external data transfer or hidden return creation. The supported execution platform is macOS with sandbox-exec: read subprocesses have no write permission, and update subprocesses can write only the selected return directory. All upstream subprocesses are network-denied. The pinned upstream executable is trusted not to deliberately escape its process group or sandbox. The guard is not a tax validator or authorization to operate on production.

## Publication boundary

Only validated receipt metadata is shareable output. The reporter accepts the fixed status enum, exact boolean flags coherent with that status, and the bound 64-hex plan hash; arbitrary extra fields, model prose and private plan values are not forwarded. Malformed verification fields fail closed instead of being echoed. Preparation displays changed-field counts rather than raw field labels. Private preparation/read streams, raw model commentary and before/after workpapers must not be copied into shared reports.

This boundary does not intercept arbitrary chat clients: callers must publish the receipt reporter's output, not free-form model text. Raw model reports may over-disclose despite instructions and are treated as private, untrusted evidence. The A grade applies to the enforced update/report path, not to a standalone prose skill or arbitrary chat agent.

## Agent-facing behavior

Compact structured stdout uses simple TOON scalars and parameterized next steps; no values or raw upstream errors. Exit 0 only for verified apply/no-op or successful prepare, 1 for operational failure and 2 for usage. Every command supports help. No arguments report capability/version context without selecting a return. This focused safety helper does not claim complete AXI certification.

The source-entry skill requires this guard for existing-entry writes and checks its receipt. Direct updates and partial-payload recovery are prohibited. Read-only reconciliation of a matching source makes no write. If guard unavailable, stop before mutation. New-entry workflows remain outside guarded coverage and require separate approval/review.

## A acceptance rubric

A requires all critical gates, not an averaged passing percentage:

1. Regression is reproduced first; complete-payload invariant and truthful receipt enforced in code.
2. Live test clones stay outside both the production document workspace and the code checkout. Live-copy tests pass preservation, full restore, no-op, stale/modified plan, changed executable, wrong context, replay, invalid patch, concurrent lock, failure rollback and safe refusal of unrelated drift.
3. Repeated skill-loaded local agent runs complete authorized reversible writes with exact full-state restoration, no direct writes and no false published success. Final publication uses validated receipt metadata; raw-model privacy findings are retained separately and never silently counted as compliant. Duplicate-source runs remain no-op.
4. Independent review leaves no unresolved critical/high issue; security/privacy and limitations documented.
5. Original production hash/path set unchanged; all evidence private; reproducible commands and install/recovery guidance exist.

This is an operational quality grade, not a measured population percentile. The A target applies to guarded source-entry updates; it does not make the unfinished six-skill suite or tax return A-grade.
