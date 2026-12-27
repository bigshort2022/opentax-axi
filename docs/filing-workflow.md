# Filing-first workflow: practical, supportable progress

## Current scope

Provides a read-only preparation queue, dated year/state engine evidence, and exact-file draft fingerprints. It does not calculate taxes, enter facts, approve a tax position, sign, pay, transmit or establish acceptance. The checkout launcher delegates parsing/dispatch to `opentax_axi/filing_cli.py`; domain code remains separate from guard orchestration, with neutral output in `opentax_axi/output.py`. See [architecture](architecture.md).

The eight federal/California TY2022–TY2025 combinations are planning placeholders, **not a determination that you owe or must file every combination**. Confirm jurisdiction/residency and original-versus-amended status from your existing private records. Keep those records authoritative; the matrix is a derived checklist, not a competing input ledger.

## Best-achievable correctness

Focus on facts and treatments that can materially change the return or its required filing method. Do not infer missing amounts as zero or choose an arbitrary dollar cutoff. Record unresolved material issues with evidence needed and a concrete next action. Resolve consequential legal uncertainty through authoritative year-specific guidance or focused professional review.

A nonmaterial residual can proceed toward review only when its classification has been reviewed and its reason, evidence and follow-up are documented. It does not disappear. Stop further research/tooling when it is unlikely to change filing decisions, material figures or required treatment.

Prior-year returns are not blanket prerequisites to current-year work. Add only explicit opening-basis/carryover dependencies; a reported prior filing alone does not prove their correctness. Work on independent ready items while waiting for a specific dependency.

## 1. Create a private derived matrix

Choose an existing owner-private directory outside this code checkout. Never place real taxpayer data in source control. The template is all unknowns, not a complete return:

Set `CHECKOUT` to the absolute path of the reviewed checkout. Commands work from any current directory without installation or `PYTHONPATH`; use only synthetic data for development. Operational use requires separately authorized private context.

```bash
umask 077
python3 "$CHECKOUT/scripts/filing-workflow" template --output "$PRIVATE_DIR/filing-matrix.json"
python3 "$CHECKOUT/scripts/filing-workflow" queue --matrix "$PRIVATE_DIR/filing-matrix.json"
```

Before recording a fact/check, identify its authoritative private source and evidence reference. Fill only documented facts. Matrix fields and issue categories are specified in [the filing contract](../specs/filing-first.md); the [candidate captain guide](../skills/opentax-filing-captain-axi/SKILL.md) explains routing. Status remains unknown until established; a filed/amended label is reported status, not independent proof of acceptance.

## 2. Choose one filing-critical action

The queue shows each year/jurisdiction, primary decision and blocking-issue count. The private HTML includes next actions, all blocking IDs, explicit dependencies, checks and documented residuals:

```bash
python3 "$CHECKOUT/scripts/filing-workflow" render \
  --matrix "$PRIVATE_DIR/filing-matrix.json" --output "$PRIVATE_DIR/filing-queue.html"
```

Open the output locally. Do not upload it. Outputs are exclusive-create; use a new filename for a changed snapshot. Source hashes identify what was assessed, not future state.

Decision guidance:

- `confirm_filing_status`: determine original versus amended workflow before assuming either.
- `blocked_on_evidence`: obtain the specifically missing material fact/reconciliation.
- `needs_classification`: do not waive a supposedly minor issue without reviewed evidence.
- `professional_review_needed`: ask a bounded question with source facts, not for an unlimited inbox review.
- `alternative_route_needed`: this tool/engine has a gap; choose a verified year/jurisdiction-specific method or qualified preparer. This does **not** mean you cannot file.
- `continue_preparation`: proceed with concrete unresolved checks; do not stall unrelated items.
- `review_candidate`: source/checklist conditions support review—not filing authorization, correctness certification or acceptance.

All blockers remain visible even where one decision is primary. Unknowns and failures are not silently converted into pass.

## 3. Check what the engine evidence actually establishes

```bash
python3 "$CHECKOUT/scripts/filing-workflow" capabilities
```

The dated public report distinguishes advertised, registered, observed and verified behavior. All eight end-to-end year/jurisdiction combinations currently remain **unverified by this capability assessment**. Federal TY2025 documentation is not evidence of California or prior-year completeness. This does not erase existing verified mechanical guard behavior, but it does prevent advertising unsupported tax-law coverage.

Use the [2026-10-16 capability summary](evaluations/2026-10-16-capabilities.md) to see sources and limits. Those dated observations were not refreshed for this refactor. If the needed scope remains unverified, route to year-correct IRS/FTB forms/instructions, another demonstrably suitable preparation tool, or a qualified preparer. Do not approximate missing rules in this wrapper or reuse the wrong year's thresholds.

## 4. Fingerprint an exact draft package

Select relative file names explicitly. The manifest must be stored outside the selected package and the code checkout. The functions read/hash only selected files; they do not generate or export a package. A refused command prints the fixed code of the contract that refused it—for example `package_changed`, `package_context_mismatch` or `invalid_rows`; see the [manifest codes](../skills/opentax-package-review-axi/references/manifest-api.md#fixed-error-codes). `FILING_WORKFLOW_CHECK_FAILED` means an untyped local failure such as an existing output file.

```bash
python3 "$CHECKOUT/scripts/filing-workflow" package-capture \
  --root "$PRIVATE_PACKAGE" --file draft.pdf --file reconciliation.csv \
  --return-ref "$OPAQUE_RETURN_REF" --tax-year 2025 --jurisdiction federal \
  --output "$PRIVATE_REVIEW_DIR/draft-manifest.json"

python3 "$CHECKOUT/scripts/filing-workflow" package-verify \
  --root "$PRIVATE_PACKAGE" --manifest "$PRIVATE_REVIEW_DIR/draft-manifest.json" \
  --return-ref "$OPAQUE_RETURN_REF" --tax-year 2025 --jurisdiction federal
```

A changed file, name, context or missing file invalidates the match. A trusted original manifest is required: hashes do not authenticate a forged manifest or establish completeness. Exclude concurrent writers; no atomic snapshot or permanent future-state guarantee is claimed. A byte/context match is not human approval, tax correctness, filing authorization or transmission.

## 5. Review and release are separate

Use the candidate validation/package guides to separate source reconciliation, schema, calculations, engine year/state coverage, rendering, qualified review, exact-package approval, separate submission authorization and actual acceptance/mailing evidence. Repository guidance is not global installation or freshly verified behavior; four candidates do not complete the six-skill suite or general AXI wrapper.

No tax return was prepared, filed, amended or accepted merely by creating this tooling. The useful next step is to populate the derived queue from existing private controls and move one identified material dependency forward—not expand model benchmarks indefinitely.

Live-copy guard checks were last run on synthetic returns on [2026-12-24](evaluations/2026-12-24-guard-interlock.md); agent evaluations have not been rerun since October. Prose research remains paused for any workspace holding taxpayer data, previous code freezes are invalidated by code changes, and this workflow does not resume it. Development and export privacy rules are in [CONTRIBUTING.md](../CONTRIBUTING.md); local credential screening is bounded and cannot certify absence of tax information. Original software is MIT and original prose/security-policy text is CC BY 4.0, with third-party exceptions preserved in [LICENSING.md](../LICENSING.md). No installation, update, hook or publication is authorized by this guide.
