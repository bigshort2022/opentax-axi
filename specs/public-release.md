# Public source release

## Goal and scope

Make the existing local OpenTax helper code understandable, reproducible and suitable for a deliberately reviewed public GitHub source release. Preserve guarded updates, read-only preparation utilities, candidate skills and opt-in research code without presenting them as one uniformly verified product.

This specification is implemented under `plans/public-release.md`. Local implementation and untracked-source reconciliation require bounded authorization; they never imply dependency installation, skill replacement, taxpayer operations, Git history rewrites or source/history upload. The reporting destination and its verified current status are documented in `SECURITY.md`. Source publication requires separate explicit authorization and completion of the release gates.

## Principles

- Privacy beats development chronology. Prefer a separate, reviewed public export over exposing unaudited private Git history. Preserve the original repository and evidence privately; do not rewrite or delete them as part of export.
- Preserve demonstrated safety before reorganizing code. Refactoring must not weaken full-payload updates, approval consumption, full-state verification, typed recovery eligibility, sandboxing, process cleanup or receipt validation.
- Source availability is not tax correctness. Documentation distinguishes implemented mechanics, dated observations, unverified coverage, candidate guides and paused experiments.
- Checkout execution beats premature distribution. The first public source release remains a zero-runtime-dependency checkout. Packaging, installers, hooks and a general AXI wrapper are separate work.

## Supported surfaces

- The guard retains prepare/apply/recover/receipt commands, explicit context, version pinning and the requirements in [guarded updates](guarded-updates.md).
- Filing preparation retains matrix assessment, offline private views, historical capability evidence and selected-file fingerprints under [filing-first](filing-first.md). Neither a review candidate nor a matching fingerprint authorizes filing.
- The four existing skill directories remain candidate/reusable guidance with their individual evaluation and installation status stated accurately. The broader six-skill suite remains unfinished.
- Prose research remains opt-in and, for any workspace holding taxpayer data, paused; synthetic-only runs follow the authorization rule in prose trust. It keeps the local-only transport, private evidence, frozen inputs, holdout separation and pending-review semantics in [prose trust](prose-trust.md). Shipping its source does not claim the study was completed.
- The synthetic pipeline creates its own workspace, and adds entries and exports draft XML only there, under [synthetic pipeline](synthetic-pipeline.md). It never opens an existing workspace.
- Outside that synthetic workspace, no new tax calculations, year/state support, writes, upstream probing, remote model calls, automatic retries, exports of tax documents, signing, submission or payment are added.

## Refactoring contract

Command names, flags, meaningful output fields, exit-code semantics, explicit approvals and filesystem side effects remain unchanged. Entrypoints must work from a reviewed checkout when invoked by absolute path from another working directory, without global skill installation or PYTHONPATH configuration.

Shared output formatting must not require importing mutation orchestration. Shared code-tree containment policy must not require importing the guard workflow. Parsing/dispatch for the guard, filing and prose workflow commands belongs in importable command modules; their checkout launchers contain only package bootstrapping and invocation. The separate opt-in live-copy verification harness retains its existing script implementation for this release. No compatibility aliases or duplicate implementations remain after caller migration.

Private-file policies remain distinct: exclusive-create preparation artifacts, replaceable private research views, code/source exclusion and selected-package exclusion are not interchangeable. Descriptor-relative package hashing remains separate from ordinary private file I/O. Refactoring does not narrow research code provenance or make previously frozen studies valid against changed code.

## Publication payload and privacy

The publication unit is an explicit list of reviewed files and exact bytes, including any intended untracked source. Git tracking status is inventory, not permission to publish. The export must not carry original Git metadata, hidden local configuration or private evidence.

Allowed material consists of reviewed source, demonstrably synthetic tests, reusable skills, generic specifications/engineering plans, sanitized documentation, approved license/attribution and reviewed automation configuration. Engineering plans in `plans/` are distinct from private operational approval artifacts such as `plan.json`.

Taxpayer information, real return fixtures, source documents, private incident narratives, historical user permissions, identifiers, private artifact paths, raw command/model reports, operational approval plans and generated private HTML are not public artifacts. Public failure descriptions use generic failure classes rather than taxpayer circumstances. Documentation sanitization must preserve safety rules and disclose evidentiary limits; it must not convert a historical failure into a pass.

Caches, bytecode, coverage databases, local environment/credential files, unreviewed archives/binaries and build outputs are excluded. Ignore rules supplement review; they do not establish that content or history is safe. Automated scanning cannot replace semantic review or establish absence of tax information. Findings and sensitive scan reports stay private; exposed credentials require rotation before publication.

Every included file, documentation link, embedded resource and synthetic fixture receives semantic review. Tests with realistic-looking synthetic identifiers require explicit synthetic provenance and narrowly scoped scanner exceptions, not blanket exemptions for tests or documentation. The reviewed export receives a file inventory and digest outside this checkout; changing its bytes invalidates approval.

## Licensing and contributor contract

The owner authorizes MIT for original software and CC BY 4.0 for original documentation, including security-policy prose. License scope must be explicit: executable code remains MIT even when embedded in documentation; existing third-party terms and required attribution remain intact. Included/adapted code, skills and documentation require compatible provenance and any necessary notices. No license is inferred from public upstream availability, and neither license grants permission to disclose private evidence.

Public documentation supplies checkout requirements, an architecture map, synthetic-only development commands, privacy rules, honest capability/status descriptions, recovery limitations and a private vulnerability-reporting route. Public issue/PR forms explicitly prohibit taxpayer data, screenshots of private workspaces, raw logs and operational plans. A usable reporting route and resolved license are release blockers, not optional polish.

## Verification and CI

All existing behavioral contracts remain covered. Tests use synthetic fixtures, isolated temporary directories and no real OpenTax workspace. Current local results and dated historical evaluation counts are labeled separately. No historical A-grade or live evidence automatically certifies the refactored revision.

A reviewed CI workflow runs on ephemeral GitHub-hosted macOS runners with declared Python/tool versions. It uses read-only repository permissions, disables persisted checkout credentials and pins third-party actions to verified full commit SHAs. It does not execute privileged pull-request-target workflows, use a self-hosted tax workstation, access private data/secrets, download OpenTax, contact a model, upload raw evidence or publish releases. Development-only Ruff installation in CI must be declared and pinned; it is not a runtime dependency.

Verification covers the complete unittest suite with ResourceWarnings treated as errors, Ruff lint/format checks explicitly naming all five extensionless scripts, safe command help/capability surfaces and synthetic end-to-end scenarios. Actual private live-copy/agent evaluations require separate authorization and remain outside hosted CI. If not rerun, documentation states that limitation and does not claim renewed live acceptance.

## Release gates

Before any public upload:

1. The exact export is semantically reviewed and locally scanned, with no unresolved privacy/credential finding. All exported history, if any, is separately cleared; the default export starts fresh and excludes private history.
2. License, ownership/provenance, required notices and a usable vulnerability-reporting route are resolved.
3. Tests, complete lint/format scope and synthetic smoke scenarios pass from the final exported tree without dependence on the original checkout. Documentation links/resources resolve inside that tree.
4. Guard preservation, rollback/recovery boundaries and truthful public output receive independent review with no unresolved critical/high issue. Unperformed live evaluation is explicitly disclosed.
5. A private record binds the reviewed file inventory and exact bytes to the proposed public release. No private evidence is uploaded to create that record.
6. The owner explicitly authorizes the GitHub destination and upload. Tool authentication is not publication consent. No automatic repository/project creation, visibility change, push, release, package publication or hooks occur.
