---
name: opentax-package-review-axi
description: Candidate read-only guide for binding explicitly selected draft files to a return/year/jurisdiction and rechecking their hashes without exports, approvals or submission.
---
# Exact draft package review — candidate, local only

A manifest answers: “Do these explicitly selected relative names, byte sizes and contents match this context and retained manifest?” It does **not** answer whether a return is correct, complete, approved, transmitted or accepted. No global installation or executable update.

## Establish scope

1. Obtain explicit private root, selected relative file-name list and context. Do not search an inbox, choose the newest output, scan a directory recursively or infer a return identity. This API reads only the selected regular files, with no copying, package creation, export, filesystem writes or approvals.
2. Context has exactly `return_ref`, `tax_year`, `jurisdiction`. Use an opaque private reference, an exact integer TY2022–TY2025 and exactly `federal` or `CA`. Do not use taxpayer names, SSNs or account identifiers as references. Reject unknown or inconsistent context; never repair it by guessing.
3. Confirm source evidence for **original versus amended** workflow before proceeding. Context's opaque reference must identify the intended return/workflow in authoritative private controls, not silently conflate original and amendment. The API does not infer or independently validate that mapping. Preserve originals; amendment preparation is a separate authorized workflow, not an overwrite.
4. Require the separately documented checks in [validation review](../opentax-validation-axi/SKILL.md): source reconciliation, schema, calculations, exact year/state engine capability, rendering and focused professional review where needed. Hash matching cannot substitute for any of them. Unsupported engines need an alternative verified route for the exact year/jurisdiction, not invented coverage.
5. Supplied exports must remain **DRAFT NOT FOR FILING**. Review the visible designation and private provenance; do not modify an original to add a label. If a draft is missing or must be regenerated, stop this read-only workflow for separately authorized preparation. No export happens here.

## Capture and independently inspect

Use `opentax_axi.package_review.capture(root, files, context)` only on the explicitly selected root/list. Review the file inventory against expected forms and attachments without assuming the inventory is complete. A missing schedule cannot be discovered by hashes alone. Inspect supplied rendered pages for correct year, jurisdiction, original/amended context, completeness, legibility and correspondence with reviewed source/calculation evidence.

The returned in-memory manifest is a **private artifact**: it contains context and relative names. The API does not save it, publish it or authorize persistence. If separately authorized, retain a trusted original privately outside the selected root and code repository using the caller's approved artifact handling. Never paste it into public logs or model transcripts. See the [API contract and fixed errors](references/manifest-api.md).

No symlinks, including any root or file parent components; no hardlinks, nonregular files, traversal, absolute supplied file names or duplicate files. Select an explicit physical root if its usual alias is a symlink; do not silently resolve supplied aliases. Exclude concurrent writers. Do not change permissions, links or production documents to make a failed capture pass.

## Reverify, not rubber-stamp

Call `verify(root, retained_manifest, context)` with the independently selected context. Verification freshly reads files and reconstructs the entire manifest, including the digest; it never trusts a supplied digest as proof. A successful result means only this bounded comparison succeeded at read time, not that the live return store still matches or that future bytes will match.

On a fixed-code error, stop and investigate privately. Changed/missing files, context mismatch and unsafe paths invalidate reliance on the earlier comparison. Do not auto-recapture and reuse an old approval. A new draft requires a new manifest and substantive review of changes. Manifests are not signatures: an attacker who replaces both files and manifest can create a matching digest. Retain an independently trusted original; exclude competing writers and retain the documented limitations.

## Decisions and permission boundaries

- Required facts or material amount/treatment unknowns route to evidence or focused professional review. Never insert zero or estimates. Unreviewed classification needs classification, not a waiver.
- Documented nonmaterial residuals may proceed to review only with reviewed classification, reason, evidence and next action. No universal monetary cutoff and no implied permission to file.
- **Professional review** addresses consequential treatment questions; **exact-package approval** is a separate explicit human decision tied to the actual selected inventory, context and digest after all applicable checks. Neither is generated by these functions or this guide.
- Even separately obtained exact-package approval is **not submission authorization**. Submission/signature/payment require their own explicit authorization and an independently supported workflow. No automatic submit/pay/sign and no legal approval here.
- Actual transmission evidence and **agency acceptance** are later, distinct evidence. A successful export, hash check, CLI exit or human approval proves neither transmission nor acceptance. An acceptance receipt also does not establish tax correctness.

Finish with bounded generic status, check counts, remaining blockers/residuals and next actions. Keep private references, names, paths, amounts, file inventories, manifests and raw exceptions out of shared output. Never report “filing ready” from these checks.
