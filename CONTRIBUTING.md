# Contributing

This project has no runtime dependencies beyond Python's standard library. Contributions must preserve guarded-update safety and distinguish implemented mechanics, dated observations, candidate guidance and paused research. Read [AGENTS.md](AGENTS.md), the [architecture](docs/architecture.md) and the relevant contract before editing.

## Specs first, then a bounded plan

1. Identify the affected contract: [guarded updates](specs/guarded-updates.md), [filing preparation](specs/filing-first.md), [prose trust](specs/prose-trust.md), or [public release](specs/public-release.md).
2. Update the spec before changing behavior. Record a bounded engineering plan under `plans/`, with acceptance criteria, ownership, safety/recovery boundaries and evidence requirements. An engineering plan is not an operational approval artifact.
3. Reuse existing flat modules and private I/O policies. Keep checkout launchers minimal, parsing in their command adapters, output formatting neutral and filing/package behavior read-only. Migrate every affected caller rather than adding compatibility shims.
4. Add meaningful synthetic behavior/boundary tests. Preserve full-payload updates, explicit context, workspace-global single-use approvals, full-state verification, typed recovery eligibility and truthful receipt publication.
5. Record only verification actually performed. Keep historical results dated and separate from current results. Documentation, tests and call sites must agree before review.

Changing code invalidates previous research freezes; it does not authorize resuming a paused study. Do not run model inference, live-copy evaluations or taxpayer operations as routine development.

## Synthetic-only development

Use generic, demonstrably synthetic fixtures in isolated temporary directories. Do not read/copy a real OpenTax workspace, real document or private operational artifact to make a fixture. Do not use taxpayer names, identifiers, financial facts, private paths, raw CLI/model logs or screenshots of private workspaces in source, tests, issues, pull requests or review attachments. Realistic-looking synthetic identifiers require explicit provenance and narrowly scoped review exceptions, never a blanket exemption for tests.

The guarded upstream contract remains macOS `/usr/bin/sandbox-exec` and a supported OpenTax version (**2.0.14** or **2.7.0**), with explicit workspace/executable/return/entry context. Do not download or upgrade upstream to make a test pass. Guard locks are cooperative and the upstream store has no transactional CAS: no concurrent raw writers or code/executable changes during an operation. Never suppress uncertainty, overwrite unrelated drift, delete approval records or infer recovery permission from a failed command.

## Local verification commands

Run from the checkout root in a separately authorized verification step:

```bash
python3 -W error::ResourceWarning -m unittest discover -s tests -v
ruff check opentax_axi tests scripts/opentax-guard scripts/live-guard-check scripts/filing-workflow scripts/prose-study scripts/synthetic-pipeline
ruff format --check opentax_axi tests scripts/opentax-guard scripts/live-guard-check scripts/filing-workflow scripts/prose-study scripts/synthetic-pipeline
```

All five extensionless scripts are listed deliberately. ResourceWarnings are errors. Ruff is an optional development tool, not a runtime dependency; installation/updates require approval. Do not substitute a narrower passing command for the agreed scope. Report exact commands, observed results and unperformed checks; these examples are not test evidence.

Entrypoints also support absolute-path execution from another current directory without installation or `PYTHONPATH`:

```bash
python3 "$CHECKOUT/scripts/opentax-guard" --help
python3 "$CHECKOUT/scripts/filing-workflow" --help
python3 "$CHECKOUT/scripts/prose-study" --help
python3 "$CHECKOUT/scripts/synthetic-pipeline" --help
python3 "$CHECKOUT/scripts/live-guard-check" --help
```

Help/capability surfaces and synthetic tests do not replace authorized live-copy/agent evaluations. Live-copy checks were last run on [2026-12-24](docs/evaluations/2026-12-24-guard-interlock.md), on synthetic returns; agent evaluations have not been rerun since October. No historical A grade or count certifies changed code.

## Privacy and publication review

- Review every proposed file's meaning, examples, links, embedded resources and provenance, including untracked source. Git tracking and ignore rules are inventory aids, not permission to disclose.
- Replace private incident circumstances with generic failure classes while retaining dates, failures, counts and evidence limitations. Do not publish historical user permissions or raw reports. Preserve original private evidence outside the public export.
- Keep operational plans, approval hashes tied to private operations, manifests, generated private HTML, study evidence and scan reports outside the repository. Do not blanket-ignore documentation, tests, JSON or HTML to avoid reviewing them.
- Bounded local credential-pattern screening has false negatives and cannot certify absence of tax information. Use separately reviewed positive/negative controls and semantic privacy review; a scanner pass is not privacy clearance. Do not upload files to a scanning service. Potentially exposed credentials require appropriate rotation before publication.
- Review the exact proposed export and its bytes separately from private Git history. Any change invalidates prior export approval. Never upload private history, raw findings or evidence to establish a public audit trail.

For vulnerabilities, follow [SECURITY.md](SECURITY.md), not public issues. Do not attach private evidence even to an initial private report; first agree on a safe minimum disclosure. A usable private reporting route is a release gate, not something this guide certifies as resolved. If a route is unavailable, hold the sensitive report/publication rather than post it publicly.

## Approval and licensing

No contribution or local tool authentication authorizes dependency installation/upgrades, OpenTax updates, skill installation/replacement, hooks, live-copy tests, model inference, taxpayer operations, commits, remote creation, history rewriting, upload or publication. Obtain separate explicit approval for the applicable action. Never infer filing, signing, submission or payment authorization from preparation or package review.

Original software is MIT-licensed; original documentation and security-policy prose are CC BY 4.0. Executable code remains MIT even in documentation. Existing third-party terms and attribution remain intact; see [LICENSING.md](LICENSING.md). Include only material with established compatible provenance. Licensing is not permission to disclose private data. Complete the [public-release gates](specs/public-release.md#release-gates) before any publication.
