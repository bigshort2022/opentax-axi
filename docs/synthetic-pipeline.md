# Synthetic household pipeline

Runs the guard, package review and filing queue end to end on two illustrative households, against a real OpenTax executable, without touching any taxpayer's workspace. The contract is in the [spec](../specs/synthetic-pipeline.md).

It checks that the tools work together. It does not check that any tax figure is right, and nothing it produces can be filed.

## What the data is

| Household | Entries | Calibrated to | Illustrative |
| --- | --- | --- | --- |
| `wage-earner` | Form W-2, Form 1099-INT | Box 1 wages: BLS 2025 median weekly earnings of full-time workers ($1,204) × 52 | Withholding, box 12 entry, interest |
| `small-business-owner` | Schedule C, four estimated payments | Receipts and total expenses: IRS SOI means per nonfarm sole proprietorship return, tax year 2022, not inflation-adjusted | Split of expenses across lines, estimated payments |

Both are single filers for tax year 2025. The dataset's `basis` list holds each calibrated amount with its derivation and source. A median worker and a mean sole proprietorship are stand-ins for "typical"; neither is a statistical sample.

Every Social Security number is in area `000` and every employer identification number has prefix `00`. Neither range is issued, so upstream validation rejects the returns under e-file identity rules. That is intended.

## Generate only

```bash
python3 "$CHECKOUT/scripts/synthetic-pipeline" generate \
  --output "$PRIVATE_DIR/dataset.json" --seed 0 --count 3
```

`--count` is households per archetype (1–50). Variant 0 is always the calibrated profile; later variants scale the headline amount by a factor drawn from the seed. The same seed and count always give the same dataset. No upstream command runs.

## Run

Choose a directory that does not exist yet, outside the checkout. Use an owner-only parent; `run` does not check it.

```bash
umask 077
python3 "$CHECKOUT/scripts/synthetic-pipeline" run \
  --binary "$OPENTAX_BINARY" --output "$PRIVATE_DIR/run-001"
```

For each household the run seeds a return, applies one correction through the guard, repeats it to confirm a no-op, retains upstream's computed and validation results, exports a draft MeF XML document, fingerprints it, and builds the filing queue. Expect about half a minute per household.

Use OpenTax 2.7.0 for a full run. With 2.0.14 the seed and guard stages work, but its computed output does not say whether the calculation finished, so the run stops at `compute` and reports `synthetic_run_incomplete`.

Output is one row per household:

```text
status: synthetic_run_verified
households: 2
taxpayer_data: false
rows[2]{id,archetype,failed_stage,rejects,decision}:
  wage-earner-000,wage-earner,none,6,blocked_on_evidence
  small-business-owner-000,small-business-owner,none,3,blocked_on_evidence
```

- `failed_stage` is `none` when every stage reported its expected status. Otherwise it names the first stage that did not, and the run report holds that stage's fixed code.
- `rejects` is upstream's count of reject-level validation rules.
- `decision` is the filing queue's primary decision. `blocked_on_evidence` is the expected result while rejects exist: a synthetic identity can never be filed. With no rejects the decision is `professional_review_needed`, because nothing checks upstream's figures.

Exit status is 0 only for `synthetic_run_verified`.

## What is in the run directory

- `dataset.json`: the generated households.
- `workspace/`: the OpenTax workspace the run created.
- `households/<id>/`: command logs, the two guard plan directories with receipts, `computed.json`, `validation.json`, `package/return.xml` with its manifest, `filing-matrix.json` and `filing-queue.html`.
- `run.json`: stage outcomes plus the return and entry identifiers, which the other tools need.

Everything is owner-only. Open `filing-queue.html` locally to see the queue view.

## Using the workspace with the other tools

The created workspace is an ordinary synthetic source for the opt-in harnesses. Take the return and W-2 entry identifiers from `run.json`:

```bash
python3 "$CHECKOUT/scripts/live-guard-check" \
  --source-workspace "$PRIVATE_DIR/run-001/workspace" --binary "$OPENTAX_BINARY" \
  --return-id "$RETURN_ID" --entry-id "$W2_ENTRY_ID" --field box1_wages \
  --artifacts "$PRIVATE_DIR/live-check-001"
```

`prose-study init` and `collect` accept the same workspace, return and entry. They freeze evidence packets without calling a model. The `run` phases need a loopback local model endpoint named at `init` and run only when the owner asks; a run that was initialized with a placeholder endpoint cannot be repointed, so start a new one.

## Limits

- PDF export is not attempted. Upstream downloads blank forms to render it, and upstream subprocesses are network-denied.
- The draft XML is exported past reject-level rules so that there is a file to fingerprint. It is not a filing artifact.
- The run approves its own guard plans. That is acceptable only because it created the workspace from synthetic data; never copy that pattern to a real return.
- Only federal tax year 2025 is seeded. The California row in the queue records a capability gap.
