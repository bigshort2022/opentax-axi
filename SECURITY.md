# Security policy

## Report privately

Use [GitHub Private Vulnerability Reporting for bigshort2022/opentax-axi](https://github.com/bigshort2022/opentax-axi/security/advisories/new), or open that repository's **Security > Advisories > Report a vulnerability** control. Sign in to GitHub and submit only the synthetic information described below. Do not open a public issue or pull request for a suspected vulnerability.

Private vulnerability reporting for this destination was enabled and verified through GitHub's API during release preparation. No test advisory was submitted, and email-notification delivery has not been tested.

If the private-report control is unavailable or GitHub refuses the submission, retain the finding privately rather than posting details publicly. Maintainers must keep access and notification settings usable. An independently verified private relationship with the owner may be used to request channel repair without transmitting sensitive details; unsolicited messages and public posts are not fallback disclosure channels.

## Supported scope and threat boundaries

This is a local, zero-runtime-dependency source checkout for guarded existing-entry mechanics and read-only preparation helpers, with candidate skill guidance and separate opt-in research tooling, paused for taxpayer data. There is no published long-term-support or backport commitment. A historical evaluation applies only to its dated revision and bounded scenarios, not automatically to changed source or every environment.

Security-sensitive behavior includes:

- **Complete payload and state preservation.** Existing-entry writes reconstruct the complete original fields object plus the authorized patch, not a patch-only payload or a form-get envelope. Exact expected full return state and the complete entry list must be verified. Successful exit status alone does not establish a successful change, preservation, tax correctness or filing readiness.
- **Explicit, single-use approval.** A plan binds the selected workspace, return/entry, executable version/hash and before/candidate state. Apply requires exact-hash approval and fresh validation. Approval is durably consumed in a private workspace-global ledger before mutation; copying/moving a plan or rolling back cannot reopen approval. A new authorization requires a fresh prepare and plan ID/hash. Never delete consumption records to replay approval.
- **Conservative typed recovery.** Automatic full-original-entry recovery is eligible only after owned process-group cleanup is confirmed, current state is parseable, and non-target inputs/metadata still match the baseline. Uncertain cleanup, a missing target or unrelated drift requires stopping for recovery rather than overwriting other work. Full-state verification must establish restoration. `failed_rolled_back` is a failed requested change, not success; `recovery_required` is not permission to retry a write. While an apply is unresolved, prepare and apply refuse the workspace; only `recover` clears that, and it writes to the return only with explicit restore approval. Do not remove locks or repair ledgers on assumption.
- **Exclusive writer, not transactional atomicity.** The upstream store has no transactional compare-and-swap. Guard locks serialize cooperating guard applies but cannot exclude raw CLI or other writers. Exclusive access to workspace state and the selected executable is an operational prerequisite. Detectable drift is refused; the helper does not claim protection against a concurrent or malicious local writer, an ABA change or post-check modifications.
- **Pinned execution and trust.** Guarded upstream operations require macOS with `/usr/bin/sandbox-exec` and an explicitly selected OpenTax executable of a supported version (**2.0.14** or **2.7.0**); unsupported platforms/versions fail closed. Python 3.11+ is the source requirement, not a claim that every Python/macOS combination was evaluated. Upstream subprocesses are network-denied; reads are write-denied and updates are confined to the selected return directory. The chosen executable and host are trusted not to deliberately escape the process/sandbox boundary. A compromised account, host or executable is outside that guarantee.
- **Private artifacts and bounded reporting.** Operational artifacts stay private and outside source/code; guarded preparation uses exclusive creation. Read-only preparation artifacts, replaceable research views and descriptor-relative selected-package hashing have distinct policies. Do not treat those policies as interchangeable. Only validated, coherent receipt metadata may be used for bounded publication. Raw upstream output, workpapers and model narratives remain private even when a model calls them safe. The reporter cannot intercept arbitrary chat output.
- **Read-only and research limits.** Selected-file fingerprints are defensive identity checks, not atomic snapshots, source accuracy, tax review or approval to sign/submit/pay. Research is opt-in and paused for taxpayer data; its source does not establish a completed study or trustworthy model prose. Model inference, actual live-copy operations and skill installation need separate authorization and are not ordinary reproduction steps.

Relevant reports include approval/replay bypass, payload loss, incorrect full-state verification, unsafe recovery eligibility, write/sandbox escape, private-file or receipt disclosure, and unintended network access. Tax-law or calculation questions, an unverified year/state capability, and upstream defects are not certified by source availability. A suspected tax error can still be security-relevant when it exposes one of these mechanical boundaries; describe that boundary with a synthetic example. Do not test against live returns, other people's systems or services you do not control.

## Safe contents of a private report

Even a private channel is **not** a destination for taxpayer evidence. Supply only:

1. The affected public source revision and component, a generic boundary/impact description, and whether the example uses a synthetic stand-in for the upstream tool.
2. A minimal, wholly synthetic reproduction in a new isolated temporary workspace, with commands using generic relative fixture paths. Include only the short, manually written expected and observed behavior needed to show the boundary failure.
3. Python and macOS versions, the tool's reported version, and relevant non-secret configuration facts. No username, home/workspace path, device identifiers or environment dump is needed.
4. A proposed safe regression or mitigation if available. Do not attach a real approval plan or permission artifact as proof.

**Never include taxpayer data or identifiers, amounts or source-document excerpts from a real case, source paths, private screenshots, raw CLI/model logs, raw model narratives, copied return state, credentials, operational approval plans (`plan.json`), ledgers or private receipts.** Do not paste real output and attempt to redact it; construct an independent synthetic example instead. Commit the synthetic fixture only after reviewing all bytes and confirming it was not derived from private evidence. Stop if a meaningful reproduction would require disclosing protected information.

## Coordinated handling

Maintainers should acknowledge receipt privately, agree a safe communication route and triage the affected trust boundary using synthetic evidence. No response-time, fix-time or support-service guarantee is currently offered. Keep reports private during investigation; request no taxpayer documents or raw logs. Distinguish a confirmed issue from an unverified hypothesis and separately review any upstream dependency implications.

For a confirmed issue, develop a minimal fix with a meaningful synthetic regression, review recovery and disclosure risks, and coordinate the advisory and release timing with the reporter. Public advisories should state affected revisions, impact, safe mitigation and credit agreed with the reporter without exposing private workspaces or operational artifacts. Do not publish weaponized details merely because acknowledgment is delayed. If real information was accidentally shared, stop copying it, privately alert the owner through an approved route, and follow the owner's containment/removal and any credential-rotation process; deleting a public post does not establish that all copies disappeared.

## Policy license

Copyright (c) 2026 OpenTax AXI contributors. This original policy prose is licensed under [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/) with the warranty/liability disclaimers in the [full legal text](LICENSES/CC-BY-4.0.txt). See [LICENSING.md](LICENSING.md) for software, code-example and third-party scope. This policy is guidance, not authorization to access private systems or data and not a promise of tax correctness.
