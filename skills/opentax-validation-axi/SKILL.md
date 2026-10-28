---
name: opentax-validation-axi
description: Candidate read-only guide for reviewing source reconciliation, schema, year/state capability, calculation evidence and unresolved issues before draft package review. Not filing approval.
---
# Validation evidence review — candidate, local only

Use for supportable preparation, not a benchmark grade. This candidate is not globally installed or an implemented tax calculator. Read-only review only: do not create or mutate returns, repair originals, export, sign, submit or pay. Do not install or update an engine or skill to complete a check.

## Bind the workflow before reviewing

Obtain explicit authorized private context: opaque return reference, tax year, jurisdiction, source workspace and selected draft/review outputs. Never select a newest return or infer residence, filing status, eligibility or prior filing. This increment covers only TY2022–TY2025 and federal/CA; each combination needs its own evidence.

Confirm whether the task concerns an **original or amended** return. Unknown filing status requires evidence before choosing either workflow. A reported prior filing or amendment is not proof of transmission or agency acceptance. Do not overwrite an original to produce an amendment; preserve original-return records and route amendment preparation to a separately authorized workflow.

## Keep these checks separate

Record status, scope, evidence reference and limitation privately for every applicable check. Unknown, pass and fail are distinct. A successful tool exit or absence of an error is not a pass for another check.

1. **Source reconciliation:** reconcile economic sources and aliases to private controls; avoid counting issuer/agency copies twice. Check the printed tax period, completeness, provenance and supplied treatment rationale. Distinguish blank, unavailable, unknown, not applicable and a sourced zero. A source hash establishes byte identity, not truth or completeness.
2. **Schema validation:** inspect the exact installed version's relevant schema and the supplied entry representation. Required fields, types and valid enumerations establish structure only—not amounts, eligibility or tax treatment. Do not fill placeholders or delete legitimate information to quiet errors.
3. **Year/jurisdiction capability:** require evidence for the exact year, federal/CA jurisdiction, engine identity and operation. Advertised or registered nodes are not observed or independently verified end-to-end preparation. Federal support does not imply CA support; current-year rules do not validate back years. Never upgrade the executable automatically.
4. **Calculation review:** review supplied independent calculation/reconciliation evidence under the correct year's and jurisdiction's rules, including explicitly identified basis/carryover dependencies. Record who or what checked which outputs and the unresolved differences. This guide/API implements no tax calculations and supplies no missing tax facts. Schema acceptance or a successful compute command does not establish calculation correctness.
5. **Rendering review:** inspect each supplied draft form and attachment for correct taxpayer/return context, period, jurisdiction, original/amended designation, readable and complete pages, schedules, totals/transcription consistency and omissions. Rendering success is not source accuracy or agency acceptance. Any separately authorized export remains **DRAFT NOT FOR FILING**; this review performs no export or changes to originals.
6. **Professional review:** consequential legal/treatment uncertainty or a review issue requires focused qualified review with the actual evidence and question. A model's confidence, package digest or generic disclaimer is not professional approval.
7. **Exact package identity:** use [package review](../opentax-package-review-axi/SKILL.md) only after explicitly identifying the selected draft files. Matching hashes do not close earlier checks, approve a tax position or certify all files in a directory.
8. **Approval, authorization and acceptance:** exact-package approval, permission to submit, actual transmission and agency acceptance are separate later events. Neither this guide nor a manifest supplies any of them. No automatic sign/submit/pay, even when every review check passes.

## Resolve uncertainty without inventing figures

- Required facts, material amounts and material treatment unknowns block the affected evidence closure: request the specific evidence or focused professional review. Do not guess zero, estimate a number or infer permission to estimate.
- An open nonmaterial uncertainty may proceed to **review**, not filing, only with reviewed classification, a documented reason, evidence and next action. No automatic dollar cutoff. If materiality/classification is unreviewed, request classification rather than silently waiving it.
- Unsupported or unverified engine coverage means **alternative_route_needed**: identify a separately verified preparation method for that exact year/jurisdiction/operation, or a qualified professional. Do not conclude the taxpayer cannot file and do not force unsupported forms through another year's engine.
- Record only explicit basis/carryover dependencies. Prior years are not blanket prerequisites; do not freeze unrelated work solely because another year is unresolved. A dependency reference is not a calculated carryover.

## Stop and report

Stop research that is unlikely to change material figures, required treatment or the next filing decision. Escalate the specific consequential question instead of chasing a general quality grade.

Keep detailed evidence, source paths, identifiers and amounts in authorized private workpapers, never public fixtures or logs. Share only bounded status/check counts and generic next actions; do not publish source excerpts or raw model/CLI output. Report what was actually reviewed, material blockers, documented residuals, alternative routes and missing review evidence. Say **review candidate**, not “ready to file,” and state that neither approval nor submission occurred.
