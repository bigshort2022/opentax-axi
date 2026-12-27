# Synthetic household pipeline

## Purpose and boundary

Exercise the guard, filing matrix, capability report and package review end to end on households that cannot be mistaken for taxpayers. The pipeline generates illustrative data, seeds it into a workspace it creates, and records what each tool reported. It is not a population model, a tax calculation, a test of tax correctness or a filing rehearsal.

The pipeline never reads, copies or writes an existing OpenTax workspace. Its output directory must not exist beforehand and must lie outside the code checkout. Nothing it produces is taxpayer data; nothing it produces is committed to this repository.

## Principles

- **Demonstrably synthetic beats realistic.** Every identifier uses a range that is never issued (Social Security area `000`, employer identification prefix `00`), and names and addresses are generic. Upstream e-file identity rules are expected to reject these returns; that rejection is reported, never worked around with plausible identifiers.
- **Calibrated is not estimated.** Only the amounts listed in the dataset's `basis` come from a named public statistic, with its derivation and period. Every other amount is an illustrative choice and is described as one. No output claims to represent a population.
- **Raw writes only where nothing exists yet.** Return creation and entry addition are outside guard coverage, so they are confined to the workspace this run created. Every later change to an entry goes through the guard.
- **Report what the tools said.** A stage records the status or fixed code it observed. Upstream computed figures are kept as private artifacts and are never marked as checked.

## Dataset

`synthetic-households/1` has exact keys `schema`, `seed`, `tax_year`, `basis`, `households`. Tax year is 2025; jurisdiction is federal. Generation is a pure function of `seed` and `count` (1–50 households per archetype): the same inputs produce an identical dataset.

Two archetypes:

- `wage-earner`: single filer with one Form W-2 and one Form 1099-INT. Box 1 wages are the BLS 2025 median usual weekly earnings of full-time wage and salary workers times 52. Social Security and Medicare amounts follow the statutory 6.2% and 1.45% employee rates on those wages. Withholding, the box 12 entry and interest are illustrative.
- `small-business-owner`: single filer with one Schedule C and four estimated payments. Gross receipts and total expenses are the IRS Statistics of Income means per nonfarm sole proprietorship return for tax year 2022, not adjusted for inflation. The split of expenses across lines and the estimated payments are illustrative; the lines sum to the total.

Variant 0 of an archetype is exactly the calibrated profile. Later variants scale the headline amount by a factor drawn from the seed and recompute dependent amounts. Each household also carries one correction: a restated source document expressed as a patch to one existing entry.

## Run

`run` takes an explicit executable and a new output directory; there is no default for either. For each household, in order:

1. **Seed.** Create a return, add each entry, then require the upstream entry listing to equal the generated entries exactly.
2. **Correct.** Apply the household's correction through guard prepare and apply. The run approves its own plan hash; this is acceptable only because the workspace is synthetic and created by the run.
3. **Repeat.** Prepare and apply the same patch again and require a verified no-op.
4. **Compute.** Retain upstream's computed return privately and require it to report completion with no failed node.
5. **Validate.** Retain upstream's validation result privately and record the reject count. Rejects are a finding, not a stage failure.
6. **Export.** Write a draft MeF XML document into a new package directory, overriding reject-level rules. The draft is a fingerprinting subject, never a filing artifact. Nothing is transmitted and upstream stays network-denied, so PDF rendering, which downloads blank forms, is not attempted.
7. **Package.** Capture a manifest of the exported file and verify it against fresh reads.
8. **Queue.** Build a filing matrix from the stage outcomes, assess it and render the private view. This stage runs even after an earlier failure.

A failed stage records its fixed code and skips the remaining stages for that household except the queue; other households continue. The run is `synthetic_run_verified` only when every household completed every stage with the expected status; otherwise it is `synthetic_run_incomplete` and the command exits 1.

## Matrix derivation

The 2025 federal row is `in_progress`. `sources` passes only when seed, correction and repeat all verified. `package` passes only when export and package verification succeeded. `calculations` stays `unknown`: nothing independent checks upstream's figures. A check is `fail` when a stage in its group failed and `unknown` when it was not reached.

Open issues on that row: a `review` issue for the unchecked calculation; a `capability` issue because the dated capability report records no verified end-to-end coverage; and, when validation reports rejects, a `required_fact` issue stating that synthetic identity and signature facts cannot satisfy e-file rules. The 2025 California row is `not_started` with a `capability` issue. Other rows stay unknown.

## Artifacts and output

All artifacts are owner-private and exclusive-create: the dataset, the workspace, and per household the command logs, guard plan directories, computed and validation results, package, manifest, matrix and queue view, plus one run report holding return and entry identifiers and stage outcomes.

Standard output is compact TOON with the run status, one row per household (identifier, archetype, failed stage or `none`, reject count, primary decision) and the report path. It carries no amounts, identifiers of persons or upstream text. Exit 0 only for a verified run, 1 for an incomplete run or operational failure, 2 for usage.

## Supported upstream

The pipeline uses whichever upstream version the guard supports and fails closed otherwise. A supported version whose computed output does not state completeness stops at the compute stage; 2.0.14 is one.
