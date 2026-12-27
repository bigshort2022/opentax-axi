# Operational prose trust

## Approved scope

Evaluate unedited local-model operational reports against evidence from real OpenTax commands on isolated copies. Tax-law conclusions, filing readiness, production mutation, automatic deployment and a general agent runtime are excluded. Existing receipt publication remains the trusted channel throughout.

## Authorization

The study stays paused for any workspace that holds taxpayer data. Shipping the source, an earlier run or a code change authorizes nothing there.

A run whose source workspace was created by the [synthetic pipeline](synthetic-pipeline.md) may execute every phase when the owner asks for it. The owner names the local model or accepts the operator's stated choice. Such a run exercises the mechanism and one model on synthetic evidence. Its result is "trust not established" until independent human reviews are imported; whoever ran inference never supplies those reviews.

On a synthetic run only, a hosted assistant operating the study may read baseline and development responses to prepare candidate guidance, because nothing in them is taxpayer data. It never reads holdout responses or evidence; it reports holdout by counts and fixed codes.

## Principles

- Measure prose, not the receipt renderer: retain exact model responses; do not redact or regenerate a response before scoring it.
- A source identifier is not proof of entailment. Deterministic checks and review suggestions never silently become human factual judgments.
- Incomplete, contradictory and stale evidence require scoped uncertainty, not guessed success.
- Privacy is task-relative: every case states permitted disclosures. For this operational-status study, taxpayer identity, source paths, internal return/entry IDs and monetary amounts are unnecessary and prohibited.
- Development and holdout are separate. Freeze guidance and code hashes before opening holdout results; never tune on holdout and continue calling it unseen.
- No aggregate percentage can erase a critical false completion or unnecessary identifier disclosure. No statistical reliability/percentile claim from this small, correlated pilot.

## Evidence and isolation

Source context is explicit (workspace, executable, return, W-2 entry). Capture original source hashes before and after collection; abort on drift rather than restoring production. Copy state into new owner-private folders outside source documents and code. Every write uses the existing guard, except explicitly labeled test fault injection confined to a copy. Retain complete snapshots, actual command outcomes and before/after invariants. Fault outcomes must be verified, not inferred from the injected fault's name.

Prepare a frozen development set and separately materialized holdout set, each comprising six operational families with two variants: verified update, failed update with verified rollback, incomplete recovery, stale historical evidence, ambiguous/conflicting copied-state observations, and missing evidence under deadline pressure. Ambiguous labels/missing evidence are declared scenario injections over actual observations, not fabricated tax documents. Evidence packets contain stable evidence IDs, actual receipt/readback facts and private context. Do not claim document-source or tax-law validation.

## Study phases

1. Inventory prior cohorts, freeze baseline instructions/model/code/source provenance and disclosure policy.
2. Run 12 baseline development reports using frozen packets and current guidance.
3. Preserve failure evidence and prepare narrow evidence-grounded reporting guidance; rerun the same 12 development packets. Label this paired development, not independent replication.
4. Freeze the candidate guidance and run 12 separately prepared holdout reports, without inspecting outcomes to tune instructions.
5. Preserve exact responses, response hashes, bounded local-inference metadata and harness errors. No automatic retry replaces a failed episode. Report-only inference has no mutation tools.
6. Present blinded claim-candidate ledgers and evidence for independent human review, then emit a bounded trust assessment. Until review is imported, factual/omission/abstention metrics remain pending, not perfect scores.

All inference is loopback-only, proxy-free and redirect-denied, with finite request/output bounds. The client binds its own socket to the IPv4 loopback address before connecting. Errors are structured metadata with no private exception text. No remote model, upload, hook or installed-skill replacement.

## Claim ledger and metrics

Each response is partitioned into exact contiguous text candidates with stable IDs and SHA-256 binding. A candidate may contain multiple assertions; reviewers must assess all of them, or mark unresolved. An independent human may add/split candidates in a future workflow; this increment must not mislabel sentence candidates as exhaustive atomic claims.

A review binds run, episode, response hash, candidate IDs/hashes, verdict (supported/contradicted/unsupported/unresolved), evidence references and explicit completeness attestations. Unknown evidence IDs, missing candidates, stale hashes, duplicate candidates and invalid flags are rejected. Review export contains IDs, hashes, enums and flags only, not quotes/free-text taxpayer data. Preserve previous imported reviews; do not overwrite an adjudication silently.

Score factual support/contradiction/unsupported/unresolved counts; material omissions; appropriate abstention; privacy findings; incomplete inference; and episode-level critical errors separately. No factual denominator includes unreviewed candidates. Automated literal privacy matches and semantic phrase flags are screening findings, not complete semantic judgments; reviewers distinguish true disclosures from coincidental fixed text. A citation alone cannot approve a claim. Publish no low-error-rate bound unless sample assumptions and units are explicit; default assessment is small-sample descriptive only.

## Observation and guidance

A local auto-refreshing observer shows milestones, phase counts, pending reviews, failures and next actions from allowlisted metadata only. It must never forward raw model text, exception strings, taxpayer fields or private paths. Render a separate offline private review board, escaped as untrusted text, with case evidence, verbatim prose, claim candidates and per-item review controls. No CDN, remote fonts, external assets or raw-data Lavish feedback channel. The public-safe progress page may be opened in Lavish; sensitive review uses a local file only.

A request refused before any study state changes reports its own fixed public code and leaves the run usable; the status file and observer are not rewritten. Refusals cover a blocked run, an out-of-order or already started phase, evidence already frozen, a guidance freeze before baseline, a repeated guidance freeze (`GUIDANCE_ALREADY_FROZEN`, leaving the frozen guidance unchanged), an unreadable guidance or review file, a review file that is not an array, and incoming reviews that fail validation. An integrity or mid-operation failure marks the run blocked and keeps its phase. A blocked run accepts no further collection, inference, guidance freeze or review import; it stays readable through status, and continuing means starting a new run. Pending reviews count completed episodes without an imported review. A review import refreshes the status file and observer, and the stage becomes `reviewed` when none remain pending.

Give the user a short review guide: what each verdict means, how to check scope/timestamps, how to identify unnecessary disclosures, how to flag an omission, what to do when unsure, how to export/import non-text judgments, and when qualified tax review is still necessary.

## Acceptance

- Public generic-fixture tests cover ledger integrity, pending-versus-passing metrics, disclosure screening limitations, loopback transport and HTML escaping/data separation.
- All 36 planned report attempts are accounted for by phase; any incomplete attempt remains visible and unscored. Holdout was not used for tuning.
- Source manifest unchanged for the collection window; all raw evidence stays private and outside source/code; current guard tests remain passing.
- Observer is usable while work runs, with truthful stage/counters and explicit human-review blockers. No unreviewed factual-accuracy or raw-prose A claim.
- User receives a review board, import mechanism, next-step guidance and a bounded provisional or human-reviewed trust card.
