# OpenTax AXI suite design — 2026-10-15

## Publication-sanitized historical design summary

This is a generalized summary of the historical proposed design, **not an active implementation plan, authorization or claim of completion/AXI compliance**. Private project circumstances, local executable-selection details and historical user permissions have been removed. Proposed scope and evidence limits remain visible. Private originals are not included.

Current implementation contracts are [guarded updates](../../../specs/guarded-updates.md), [filing preparation](../../../specs/filing-first.md), [prose trust](../../../specs/prose-trust.md) and [public release](../../../specs/public-release.md). See [architecture](../../architecture.md) for the refactored checkout. Live-copy and agent evaluations have not been rerun for this refactor; historical designs/counts do not certify it.

## Historical scope and principles

The design proposed a dedicated taxpayer-free repository of six reusable local preparation skills, with a later thin AXI CLI only after verifying upstream contracts. It excluded general jurisdiction coverage, tax-law automation, remote services, payment and submission from the initial scope.

- Distinguish unknown, unavailable, not applicable and zero.
- Reconcile economic-source identity before adding or changing entries; avoid duplicate income/deductions.
- Bind workspace, return, tax year and jurisdiction explicitly; never choose a newest return automatically.
- Keep preparation, data entry, package approval, submission authorization and actual acceptance separate.
- Fail closed on unsupported schemas/capabilities; do not reshape facts to fit an interface.
- Keep taxpayer facts, identifiers, real documents, financial values, private paths and raw operational evidence outside reusable assets.

The historical approach combined guidance for judgment/evidence boundaries with later deterministic discovery/output handling. It did not establish that either prose guidance alone or an unverified wrapper could make mutation safe.

## Proposed six-skill roles

1. **Filing captain:** establish selected context, prioritize a material dependency and route bounded preparation work; do not infer readiness.
2. **Node mapper:** inspect exact schemas/graphs while distinguishing registration from independently verified end-to-end support.
3. **Source entry:** reconcile identity/provenance, capture original state and verify authorized changes. The later implemented guard restricts covered mutation to existing entries with complete payloads; historical add-entry ambitions are not delivered guard coverage.
4. **Crypto losses:** separate accounting reconciliation, basis/carryover dependencies and legal treatment questions; diagnostic bridges must not become additive tax entries.
5. **Validation:** distinguish schema, computations, reconciliation, year/state coverage, rendering and qualified legal review. Passing business rules is not a complete-return certificate.
6. **Package review:** bind selected exact bytes/context to review and approval; material changes invalidate approval. Approval is not submission or acceptance.

At the current public-source preparation stage, four candidate directories are present: source-entry, filing-captain, validation and package-review. The six-skill suite remains unfinished; node-mapper/crypto-loss roles in this design are not additional delivered candidates. Historical references to earlier external guidance do not establish current repository contents or installation. Each candidate must independently state safety limits; loading a captain cannot be a prerequisite for basic safety.

## Repository and installation proposal

Canonical candidates live under `skills/<name>/SKILL.md`, alongside generic specs and synthetic tests. Copied live state, raw logs, operational plans and private reports stay outside source documents and code with owner-only permissions.

A local installer with dry-run, collision detection and verified backups was a **proposal**, not a delivered installer. No skill installation/replacement, hooks, tool upgrades, remote creation or publication is authorized by this design. Checkout execution now needs neither installation nor `PYTHONPATH`. Original software is MIT and original prose/security-policy text is CC BY 4.0, with existing third-party exceptions preserved; see [LICENSING.md](../../../LICENSING.md).

## Observed upstream baseline at design time

The 2026-10-15 design record reports read-only version/help inspection of OpenTax **2.0.14**. It noted potentially differing local installations; explicit executable selection was therefore required. Advertised help covered discovery, return reads/validation/export, delivery-related operations and form operations. Advertising did not verify actual output formats or operation behavior. Earlier version observations were historical, not proof of the selected version's contract.

Only version/help inspection informed this design; it did not query or modify taxpayer returns. No new upstream/source evidence was collected for this publication rewrite. The later guard contract pins 2.0.14 and macOS `sandbox-exec`, denies upstream network access and requires explicit context/exclusive writers. The upstream store has no transactional CAS; a cooperative guard lock does not control raw writers.

## Historical verification ambitions and current limits

The design proposed baseline-versus-skill behavior trials on separately authorized disposable copies, with source-integrity manifests, original-state isolation, network denial, confined writes, private traces and exact restoration checks. A trial would require new explicit approval; historical permission is neither reproduced nor reusable here. No private data may be uploaded to a remote evaluator.

Proposed probes included discovery/read errors, reversible mutation, broader add/delete operations and computation/validation. **This proposal does not implement or authorize them.** Current guard coverage is narrower: existing-entry complete-payload updates only, with single-use workspace-global approvals, full-state verification and typed recovery eligibility. Failure recovery is not successful completion. No submission, payment or external delivery is covered.

Static frontmatter/reference review, synthetic contract tests, actual command trials and skill-loaded behavior evaluations are distinct evidence classes. Synthetic tests do not become live-agent acceptance, and successful CLI exits do not establish preservation, tax correctness or readiness. Broader historical verification ambitions remain unfinished rather than silently counted as passed.

## Later CLI ambitions, not certification

The design proposed structured bounded TOON, useful aggregates, contextual empty states, typed errors/exit codes, explicit context and parameterized next steps. It required format/version-specific evidence and safe handling of unexpected output without echoing private payloads. A general AXI wrapper and full AXI certification remain unfinished.

The current code separates three command adapters and neutral output from a flat safe core; it does not complete every historical ambition. Optional operational-prose research remains paused, code changes invalidate earlier freezes, and no resumption or inference is authorized by this document. Use current specs and bounded reviewed engineering plans for future work, not this historical summary as an execution checklist.
