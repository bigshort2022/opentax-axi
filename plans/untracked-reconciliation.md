---
status: done
depends: []
specs:
  - specs/public-release.md
---
# Reconcile untracked source without losing private work

## Scope

Reconcile nonignored untracked files before executing the public-release refactor. Preserve every original file and the original Git index. Local source management does not grant consent to publish, discard work, access taxpayer state or operate on a separate project.

## Implements

- `specs/public-release.md`: explicit tracked/untracked inventory, intended source preservation, private-only exclusions and exact-file publication review.

## Approach

1. Capture tracked and untracked file inventories and SHA-256 hashes in an owner-private location outside this checkout. Preserve all current source/document bytes, including the unrelated roadmap, before editing. The initial execution inventory contains 63 source/document files: 50 tracked and 13 untracked; the latter includes the two newly authored public-release planning files.
2. Classify these twelve untracked files as intended generic project material, subject to final semantic review before staging:
   - `docs/prose-review-guide.md`
   - `opentax_axi/prose.py`
   - `opentax_axi/prose_local.py`
   - `opentax_axi/prose_study.py`
   - `opentax_axi/prose_view.py`
   - `plans/public-release.md`
   - `scripts/prose-study`
   - `specs/public-release.md`
   - `tests/test_prose.py`
   - `tests/test_prose_local.py`
   - `tests/test_prose_study.py`
   - `tests/test_prose_view.py`
3. Preserve unrelated private-only planning material unchanged. Record its exact path and exclusion decision only in the owner-private reconciliation manifest, and use the checkout's local `.git/info/exclude`, not a broad public ignore pattern. Do not stage, move, delete, sanitize in place, execute or publish that material. Its contents provide no authorization for this task.
4. Create an owner-private isolated implementation worktree outside the checkout, using a new release branch. Overlay the preserved current tracked/untracked project files, rather than assuming HEAD includes the current work. Keep unrelated private-only material out of the public export. Agents own disjoint files and may not manipulate Git or overwrite another owner's work.
5. After implementation and review, integrate only intended changed/new project files into the original checkout. Before each integration, compare the original file against its captured baseline and stop on unexpected drift rather than overwriting another writer. Do not integrate the private-only roadmap or Git metadata.
6. Stage only the exact reviewed source/document paths, including formerly untracked project material and requested release additions. Do not use catch-all staging, commit, rewrite history or upload automatically. Retain any pre-existing index content. New unrelated/unreviewed files are not implicitly included.
7. Reconcile the initial inventory against the final tracked/indexed files and local private-only exclusion. Keep detailed manifests private; report only safe paths, categories and counts. Staging does not equal privacy clearance or public release approval.

## Validation

- [x] An owner-private baseline snapshot and manifest preserve every initial tracked/untracked file; no original file was deleted.
- [x] The unrelated private-only roadmap remains byte-identical and locally excluded, not staged or exported.
- [x] The isolated implementation contains intended untracked source as well as tracked current work, rather than only HEAD.
- [x] Reviewed formerly untracked project files and approved new additions are explicitly staged without broad staging or loss of pre-existing index content.
- [x] Original-source drift checks pass during integration; unexpected concurrent edits are preserved rather than overwritten.
- [x] Original Git history and production workspaces remain untouched; no source/history publication occurs. Reporting-service setup is separate from source reconciliation and requires its own explicit authorization.

## Risks / unknowns

- Current work includes unrelated private-only planning material. Its presence does not permit execution or publication.
- Git tracking and ignore status cannot establish that content is safe. Semantic review and final export verification remain separate release gates.
- The implementation worktree contains local historical documentation for review, not automatically approved public material.

## Notes

Local reconciliation completed with owner-private baseline copies and exact-byte drift checks. Twelve intended initially untracked source/document files and fourteen release additions were explicitly indexed within 41 task-owned staged paths; no nonignored untracked files remained. Unrelated private-only material stayed byte-identical, locally excluded and absent from the public export. Original baseline snapshots remain intact. No catch-all staging, local commit, history rewrite, source upload or taxpayer operation occurred. Reporting-service setup is recorded separately in the security policy.

## Follow-ups

Tracked as: a separately authorized upload of the reviewed public export under `plans/public-release.md`. Staging is not publication permission.
