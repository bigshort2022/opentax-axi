---
status: done
depends: []
specs:
  - specs/public-release.md
  - specs/guarded-updates.md
  - specs/filing-first.md
  - specs/prose-trust.md
---
# Public Source Refactor and Release Implementation Plan

> **For agentic workers:** Use `subagent-driven-development` or `executing-plans` when implementation is explicitly authorized. Follow the repository safety boundaries and complete the validation gates before closing this plan. Creating this plan does not authorize its execution or publication.

**Goal:** Refactor the current helpers into clearer command/library boundaries and prepare an exact, privacy-reviewed public GitHub source payload without weakening guarded writes or overstating tax coverage.

**Architecture:** Keep the flat, standard-library Python package and existing domain modules. Extract only shared formatting/location policy and script-hosted command orchestration; retain checkout launchers, private artifact rules and existing public command contracts. Stage publication separately from the private repository and its history.

**Tech stack:** Python 3.11+, unittest, optional development-only Ruff, macOS sandbox-exec for supported upstream operations, GitHub Actions for synthetic checks only.

## Scope

In scope: all current source modules, four existing scripts, synthetic tests, four candidate skill directories, public-safe specifications and documentation, license/provenance, contributor/security guidance, synthetic CI and a reviewed public export. Untracked intended source is included in the review; a committed-files-only export is insufficient. The opt-in live-copy harness is reviewed and verified but not structurally rewritten; only the three workflow commands use thin launchers.

Out of scope: tax calculations, new year/state support, completing the six-skill suite, resuming the paused prose study, upstream upgrades, a general AXI wrapper, wheel/PyPI distribution, installers/hooks, replacing installed skills, production or private live-copy operations, Git history rewrites, automatic GitHub repository/project creation or upload. Those require separately bounded work or authorization; none is required to publish honest experimental source.

Implementation uses an owner-private isolated worktree overlaid with current source, preserves unrelated work and integrates with baseline drift checks. Original software is MIT-licensed and original documentation/security-policy prose is CC BY 4.0. Local engineering work never implies dependency installation, taxpayer operations, Git history rewrites or source/history upload; each applicable action requires fresh bounded authorization. Validation boxes are checked only against observed evidence.

## Implements

- `specs/public-release.md`: reviewed publication payload, minimal architectural cutover, reproducible checkout, truthful status, license/provenance, contributor/security boundaries and release gates.
- `specs/guarded-updates.md`: unchanged complete-payload, approval/replay, full-state verification, process cleanup/recovery and reporter invariants during the refactor.
- `specs/filing-first.md`: unchanged private read-only preparation decisions, dated capability evidence and selected-package fingerprints.
- `specs/prose-trust.md`: preserved experimental code, loopback-only inference, private evidence separation and code/input freeze behavior; not completion of the study.

## Evidence and baseline

Observed during planning on 2026-10-27:

| Check | Observed result | What it does not establish |
|---|---|---|
| `python3 -W error::ResourceWarning -m unittest discover -s tests -v` | 190 tests passed, 7.718 seconds | No fresh real-upstream or local-agent evaluation |
| Documented Ruff lint/format commands | Passed; 35 files formatted | The two newer extensionless scripts are outside that explicit command |
| Explicit Ruff lint/format of `scripts/filing-workflow scripts/prose-study` | Passed; 2 files formatted | No security/privacy certification |
| Safe command surfaces | Guard no-argument context and filing/research help ran | No return selected or mutated |
| Synthetic filing CLI smoke, launched from another cwd | Eight unknown decisions; filing not authorized; package match accepted; changed bytes refused | No tax correctness or real document validation |
| Local tools | Python 3.11.2; Ruff 0.14.11 | Not a supported-version survey |
| Local Git inventory | 50 tracked files; 11 untracked/nonignored files; 14 reachable commits; 9 refs; no tracked files matched current ignore rules | History contents, metadata and untracked contents are not privacy-cleared |
| Publication metadata | No tracked root LICENSE, SECURITY.md, CONTRIBUTING.md or GitHub workflow | Full ownership/provenance review remains necessary |

Counts describe the pre-plan checkout, not a promise that future refactoring preserves incidental counts. Current tests differ from historical evidence counts in the README; keep those histories dated rather than replacing them with this run.

### Evidence-backed seams

- `opentax_axi/cli.py:17-32` owns `scalar`/`emit`, but both filing and research scripts import `emit` from the guard CLI (`scripts/filing-workflow:10`, `scripts/prose-study:11`). This is import coupling, not evidence that filing commands perform writes.
- `opentax_axi/guard.py:39-43` owns code-tree exclusion, while the filing script imports it solely for output-location policy (`scripts/filing-workflow:13,33-41`). Move the policy, not mutation orchestration.
- `scripts/filing-workflow:17-227` and `scripts/prose-study:17-135` embed command parsing/dispatch. `scripts/opentax-guard:1-10` already demonstrates the thin-checkout-launcher pattern.
- `opentax_axi/prose_study.py:24,127-160` binds code-tree paths, skill resources and frozen provenance to the checkout. Keep the layout and complete package-file provenance; adding modules invalidates old study freezes by design.
- `opentax_axi/package_review.py:106-210` has descriptor-relative path/race protections. It is not interchangeable with ordinary file helpers in `storage.py`.
- Privacy review identified private-context narrative and historical permission categories in `docs/evaluations/` and the old suite design. Do not reproduce those details in new public materials. No history-content clearance was performed.

### Approach options

1. **Minimal boundary refactor plus sanitized export — recommended.** Preserves demonstrated mechanics, improves contributor navigation and limits publication exposure. Cost: a new public history needs independent attribution/notices.
2. **Documentation-only publication.** Least code risk, but leaves script-hosted orchestration and avoidable guard imports; does not satisfy the requested refactoring as well.
3. **Full package/CLI rewrite with retained history.** More migration, checkout/resource/provenance and privacy risk without evidence of a need. Do not choose it for this release.

## Approach

### Execution rules

- Review and accept the proposed public-release contract before implementation. Amend the spec first if the intended behavior changes; do not silently widen this plan.
- Preserve unrelated/uncommitted user changes. Before implementation, inventory intended source and select an isolated worktree or separate copy that includes the intended untracked work; do not assume a worktree made from HEAD contains the whole current codebase.
- Check language-server references for moved exported functions if a server is available; otherwise use explicit repository-wide symbol search. Migrate every caller/test in the same cutover. No re-exports or compatibility aliases remain.
- Keep refactor commits separable from privacy documentation changes. Run focused behavioral checks after each completed slice and one complete verification run after integration; agents do not run competing mid-flight full suites.
- Preserve distinct private I/O policies; do not create a generic CLI framework, storage abstraction, plugin system or capability auto-prober.

### Task 1 — Define and review the public payload

**Files:** `.gitignore`, `README.md`, all intended files in `opentax_axi/`, `scripts/`, `tests/`, `skills/`, `specs/`, `plans/`, `docs/`; proposed new public files named in subsequent tasks. Private review manifests/reports stay outside the checkout.

- [x] Inventory tracked, untracked and ignored files before editing. Use `git ls-files -z`, `git ls-files --others --exclude-standard -z` and `git ls-files --cached --ignored --exclude-standard -z`. Consume results locally; report categories/counts rather than private paths or content.
- [x] Record the initial file/hash inventory and all intended source additions privately. Do not use `git archive HEAD`, `git add .`, recursive directory upload or a repository mirror as the publication process.
- [x] Review every proposed source/test/skill/document file semantically. Replace private-context narrative with generic failure classes in the public copy, or exclude a private document and repair its inbound links. Keep original evidence and history private. Generic engineering plans may ship only after review; operational approval JSON never ships.
- [x] Distinguish explicit synthetic fixtures from real identifiers/data. Keep any scanner exceptions exact, justified and narrowly scoped. A regex match or clean scan is not a semantic privacy decision.
- [x] Extend `.gitignore` for `.env`/`.env.*`, editor/test/type-checker caches and build metadata only as justified by actual development use. If a future generic `.env.example` is introduced, review and explicitly permit that exact file. Do not blanket-ignore JSON, HTML, PDFs or entire docs/tests directories to hide findings. Ignore rules do not sanitize tracked files or history.
- [x] Choose a fresh sanitized public export as the default. If the owner instead requests retained public history, halt publication and separately audit all exported refs, historical blobs/paths, messages and author metadata. Do not rewrite history as an implicit refactor step. Rotate any discovered exposed credentials; do not place matches in public issues or logs.

**Gate:** Every candidate file has a private include/sanitize/exclude decision; intended untracked features are accounted for; no private evidence or original `.git` metadata is selected. Review is repeated after final edits.

### Task 2 — Decouple shared formatting and containment policy

**Create:** `opentax_axi/output.py`.

**Modify:** `opentax_axi/cli.py`, `opentax_axi/storage.py`, `opentax_axi/guard.py`, `scripts/filing-workflow`, `scripts/prose-study`, `tests/test_cli_dispatch.py`. Update any further callers found by references.

- [x] Move the current `scalar` and `emit` implementations verbatim from `cli.py:17-32` into `output.py`, with their existing `json`/`re` imports. Change CLI and both scripts to import from `opentax_axi.output`/`.output`. Remove the old implementations and imports that become unused.
- [x] Move `reject_code_location` verbatim from `guard.py:39-43` into `storage.py`. Its `Path(__file__).resolve().parents[1]` still identifies the checkout because both files remain direct children of `opentax_axi/`. Import it from storage in guard and filing code. Remove its old guard definition, without changing call ordering or error codes.
- [x] Update the scalar boundary test to import the owning output module directly rather than retaining `cli.scalar` as an alias. Keep output semantics for reserved scalar strings, quotes/newlines and booleans. Do not add tests that merely assert forwarding/import topology.
- [x] Preserve guard tests for artifact/workspace-in-code rejection **before** any command log, receipt, ledger or lock creation. Keep exact approval, replay, rollback and unrelated-drift behavior unchanged.

The relocated containment function is exactly:

```python
def reject_code_location(path, error_code):
    code_root = Path(__file__).resolve().parents[1]
    location = Path(path).resolve()
    if location == code_root or code_root in location.parents:
        raise GuardError(error_code)
```

**Focused checks:**

```bash
python3 -W error::ResourceWarning -m unittest discover -s tests -p 'test_cli*.py' -v
python3 -W error::ResourceWarning -m unittest discover -s tests -p test_guard.py -v
python3 -W error::ResourceWarning -m unittest discover -s tests -p test_storage.py -v
python3 -W error::ResourceWarning -m unittest discover -s tests -p test_reporting.py -v
```

**Gate:** No user-visible command/schema/error change; code-tree rejection and typed reporter privacy remain enforced. No mutation-module import is needed merely to format output or exclude code-tree destinations.

### Task 3 — Extract the filing command module

**Create:** `opentax_axi/filing_cli.py`.

**Modify:** `scripts/filing-workflow`, `tests/test_filing_workflow.py`, `docs/filing-workflow.md`.

- [x] Move `Parser`, `read_private`, `destination` and `main(argv=None)` from the script into the command module. Preserve parser descriptions/examples, commands, flags, output ordering/fields, fixed public errors and explicit exit codes. Set the root parser program name explicitly to `filing-workflow`; otherwise moving code can make help depend on the invocation path.
- [x] Apply the shared imports from Task 2. Preserve the 1 MiB private-input limit, exclusive-create outputs, selected-package/code-tree exclusions and `filing_authorized: false` semantics. Do not alter matrix decisions, capability evidence or descriptor-relative package hashing.
- [x] Replace the executable script with the thin launcher below, matching the existing guard launcher pattern.

```python
#!/usr/bin/env python3
"""Run the filing workflow from a checkout."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from opentax_axi.filing_cli import main

raise SystemExit(main())
```

- [x] Retain subprocess behavior tests. Extend them only for currently undercovered consumer boundaries: a selected generic package captures/verifies unchanged bytes; changed bytes or context fail without echoing a private sentinel; output inside selected package/code is refused without artifact creation; a malformed/missing matrix never leaks its path. Use fresh external temporary directories, not fixtures containing real returns.
- [x] Where the touched test module uses a try/except import fallback plus a bare feature-existence assertion, replace it with the direct real import and keep the behavioral tests. Do not add source-text, wrapper-forwarding, wording-only or incidental-count assertions.

**Focused check:**

```bash
python3 -W error::ResourceWarning -m unittest discover -s tests -p 'test_filing*.py' -v
python3 -W error::ResourceWarning -m unittest discover -s tests -p test_package_review.py -v
python3 -W error::ResourceWarning -m unittest discover -s tests -p test_capabilities.py -v
```

**Gate:** The old command path works from another cwd and produces the same preparation/fingerprint behavior. No direct OpenTax update path or public forwarding of private assessment prose is introduced.

### Task 4 — Extract the experimental research command module

**Create:** `opentax_axi/prose_cli.py`.

**Modify:** `scripts/prose-study`, `docs/prose-review-guide.md`; add `tests/test_prose_cli.py` only for meaningful error/privacy/lifecycle boundaries not already covered.

- [x] Move the existing `Parser` and `main(argv=None)` into `prose_cli.py`. Preserve the opt-in description, explicit six commands and arguments, restrictive umask timing, fixed error output and blocked-state handling. Set parser program name to `prose-study`.
- [x] Reduce the script to the same checkout-launcher pattern as Task 3, importing `opentax_axi.prose_cli.main`. Use `output.emit`, not the guard CLI formatter.
- [x] Keep `prose_study.py`, `prose.py`, `prose_local.py` and `prose_view.py` in their existing locations. The existing `code_manifest()` already includes new top-level package Python files. Verify newly added executable logic participates in code freeze; never narrow hashes or rewrite old study manifests to avoid stale-code refusal.
- [x] Smoke safe help/no-argument surfaces. For permanent tests, cover unknown/malformed argument privacy and a missing/stale run failing with the bounded public code; verify no collection/inference is triggered. Do not use successful help/import/forwarding as the sole justification for a new permanent test file.
- [x] Document that old study freezes are historical and changed code needs a newly initialized study if the owner later resumes research. No real `init`, `collect`, `run`, holdout opening, remote model request or skill deployment occurs for release preparation.

**Focused checks:**

```bash
python3 -W error::ResourceWarning -m unittest discover -s tests -p 'test_prose*.py' -v
python3 scripts/prose-study
python3 scripts/prose-study --help
```

**Gate:** Experimental source stays available without implying completed research. Input/code-drift refusal, loopback/proxy/redirect limits, honest pending-review scores and private-view/observer separation are unchanged.

### Task 5 — Make the public contract usable and legally releasable

**Modify:** `README.md`, `docs/filing-workflow.md`, `docs/prose-review-guide.md`, reviewed generic documentation, `.gitignore` and `AGENTS.md` verification instructions if the complete script scope changes.

**Create:** `docs/architecture.md`, `CONTRIBUTING.md`, `SECURITY.md`, `LICENSE`, `.github/ISSUE_TEMPLATE/bug_report.yml`, `.github/PULL_REQUEST_TEMPLATE.md`; create `NOTICE` only if the provenance review requires it.

- [x] Apply MIT to original software and CC BY 4.0 to original documentation/security-policy prose. Preserve existing third-party notices and make code examples MIT. Use authoritative full license texts and accurate contributor attribution; resolve incompatible or unverified third-party provenance before export.
- [x] Make the README distinguish: guarded mechanical update helper; read-only preparation tools; four candidate guides with individual installation/evaluation status; paused experimental prose tooling; unfinished broader suite/general wrapper. Preserve macOS/sandbox-exec and upstream 2.0.14 requirements. Do not infer all Python/macOS releases or tax years/states are verified.
- [x] Keep checkout execution as the installation contract. `pyproject.toml` remains development-tool configuration; do not add build metadata, console-script packaging, version promises, a resource resolver or automatic installers merely for GitHub publication.
- [x] Add a compact architecture map showing the guard core (`contracts/storage/runner/client/guard/reporting`), neutral output module, command adapters, filing domain and optional research. Explain private artifact boundaries and the upstream no-CAS/exclusive-writer limitation.
- [x] Document the exact complete verification commands below, synthetic smoke, no taxpayer data in issues/tests, how to update specs/plans, separate private live-test authorization and no inferred permission from previous design/evaluation prose.
- [x] Establish an owner-approved private vulnerability route in SECURITY.md. Prefer GitHub Private Vulnerability Reporting when configured, otherwise an approved maintained contact. A promise to enable it later is not a completed gate. Public issue/PR forms warn against taxpayer data, private screenshots, raw logs, source paths and approval plans; request only synthetic reproduction and tool versions.
- [x] Sanitize or exclude private-context documentation in the public export, including historical user-authorization language. Repair every affected link and keep grade/test counts dated and scoped. Do not rewrite historical done plans to claim new validation; any exported redaction must be identified as a publication-sanitized version with originals retained privately.

**Gate:** No missing license/provenance or reporting route; every public capability/installation/evidence claim is scoped and dated; linked files and runtime skill resources are present in the export. Source publication does not silently install anything.

### Task 6 — Add synthetic-only CI and verify the integrated code

**Create:** `.github/workflows/ci.yml`.

**Modify:** `pyproject.toml` only if a Ruff include rule is genuinely needed; prefer explicit executable paths in checks. CONTRIBUTING/AGENTS must match the chosen complete scope.

- [x] Use ordinary `push` and `pull_request` triggers, ephemeral GitHub-hosted macOS, explicit Python 3.11 and a declared runner label verified as available at execution time. CI compatibility results do not establish live OpenTax support on that host. Do not use a self-hosted tax machine or privileged `pull_request_target` checkout.
- [x] Set workflow `permissions: contents: read`, finite job timeout and checkout `persist-credentials: false`. Pin checkout/setup actions to full SHAs verified from their official repositories; do not invent hashes. Supply no private secrets, taxpayer fixtures, model endpoint or upstream executable.
- [x] Declare and pin development-only Ruff. The observed baseline is 0.14.11; changing it is an explicit reviewed tool update, not an incidental publication step. CI may install that declared dev tool in its ephemeral environment; do not install/update local tools without permission. Runtime execution remains stdlib-only.
- [x] Run these exact integrated checks; naming all extensionless scripts is deliberate. Passing `ruff check scripts` alone does not establish they were discovered.

```bash
python3 -W error::ResourceWarning -m unittest discover -s tests -v
ruff check opentax_axi tests scripts/opentax-guard scripts/live-guard-check scripts/filing-workflow scripts/prose-study
ruff format --check opentax_axi tests scripts/opentax-guard scripts/live-guard-check scripts/filing-workflow scripts/prose-study
```

- [x] Exercise safe no-argument/help surfaces for all command adapters and `live-guard-check --help`. Run the synthetic artifact smoke below from outside the checkout. It must clean its temporary files and never use private source state.
- [x] Have an independent reviewer assess the integrated diff and actual safety boundaries, especially moved containment policy, all caller migrations, script CLI behavior and public evidence claims. Resolve critical/high issues before release staging.
- [x] If any new claim of current live/agent acceptance is desired, obtain separate authorization and perform fresh live-copy evaluations outside source/code with private evidence. Otherwise explicitly state those evaluations were not rerun. Synthetic fixtures and CI cannot certify real upstream or local-agent behavior.

**Gate:** Full suite, complete lint/format and observable synthetic smoke pass. CI definition is reviewed locally; hosted CI is not claimed to have passed until a separately authorized upload actually runs it.

#### Reproducible synthetic artifact smoke

Run from the final candidate checkout; the child CLIs execute from an unrelated cwd. This code creates only clearly synthetic files, not tax documents or real workspace state.

```bash
python3 - <<'PY'
import json
import subprocess
import sys
import tempfile
from pathlib import Path

repo = Path.cwd().resolve()
script = repo / "scripts/filing-workflow"
with tempfile.TemporaryDirectory(prefix="opentax-synthetic-release-") as temporary:
    root = Path(temporary).resolve()
    root.chmod(0o700)

    def run(*arguments, expected=0):
        result = subprocess.run(
            [sys.executable, str(script), *map(str, arguments)],
            cwd="/", capture_output=True, text=True, timeout=10,
        )
        assert result.returncode == expected, ("unexpected_exit", arguments[0])
        return result.stdout

    matrix = root / "matrix.json"
    run("template", "--output", matrix)
    assert all(row["filing_state"] == "unknown" for row in json.loads(matrix.read_text())["rows"])
    output = run("queue", "--matrix", matrix)
    assert output.count("confirm_filing_status") == 8
    assert "filing_authorized: false" in output
    run("render", "--matrix", matrix, "--output", root / "queue.html")
    run("render", "--matrix", matrix, "--output", root / "queue.html", expected=1)

    package = root / "package"
    package.mkdir(mode=0o700)
    selected = package / "synthetic.txt"
    selected.write_text("Synthetic release fixture; not a tax document.\n")
    selected.chmod(0o600)
    manifest = root / "manifest.json"
    context = ["--root", package, "--return-ref", "synthetic-example",
               "--tax-year", "2025", "--jurisdiction", "federal"]
    run("package-capture", *context, "--file", "synthetic.txt", "--output", manifest)
    assert "selected_bytes_and_context_match" in run("package-verify", *context, "--manifest", manifest)
    selected.write_text("Changed synthetic bytes.\n")
    # Updated after closeout: the command now names the reason.
    assert "package_changed" in run("package-verify", *context, "--manifest", manifest, expected=1)
print("Synthetic release smoke passed; temporary artifacts removed.")
PY
```

This smoke proves observable filing CLI behavior, not guard mutation mechanics. Existing guard integration tests additionally exercise complete update/no-op/replay/recovery against a clearly labeled synthetic store; they do not replace real upstream verification. For rendered UI changes, inspect the actual generated synthetic local HTML in a browser before deleting it; no new UI behavior is planned here.

### Task 7 — Stage the exact release, without uploading

**Files:** A new separate public export containing only approved files; its private manifest/report lives outside both source checkout and taxpayer workspaces. No original files/history are deleted.

- [x] After implementation, repeat semantic privacy review over every final included file and newly added document/CI/template. Review templates for indirect disclosure prompts, not only embedded secrets.
- [x] Construct an explicit file allowlist including intended formerly untracked source and required skill resources. Copy those exact reviewed bytes to a separate staging tree; reject symlinks/unreviewed binaries and do not carry original `.git`, caches, env files, coverage databases, private HTML, raw logs or operational plans. Do not initialize a public repo or transmit the tree yet.
- [x] Perform offline credential-pattern screening with synthetic positive/negative controls and keep findings outside the export. For this execution, use bounded standard-library rules for private keys, provider-token patterns, credential URLs, suspicious secret assignments and actual private-path candidates; no scanner installation or external scanning service is needed. Review each finding and keep exceptions exact, never directory-wide. This execution-method amendment does not claim comprehensive secret detection: separate semantic review of every included file remains mandatory.
- [x] Audit the staged tree's relative links, imports, documentation references and skill-resource loading. Run the complete commands and synthetic smoke **from that tree**, with no PYTHONPATH or imports from the original checkout. Verify safe guard/research entrypoints by absolute path from another cwd. The original private clone must not be required.
- [x] Record a final exact-byte file inventory and digest privately after verification. Re-review if any exported byte changes. Commit/tag author metadata for a later fresh public repository also needs approval; do not copy identities or private messages from the original history automatically.
- [x] Deliver the ready-to-upload tree location and sanitized gate results privately to the owner. State any unperformed live or hosted checks. No automatic upload follows completion of this task.

**Separate publication authorization:** After all gates pass and the owner supplies/approves the destination, use the `gh-axi` skill and installed CLI help to check local authentication/permissions, destination/visibility and the approved digest. Create/push only the reviewed fresh source payload after explicit upload authorization. Do not request pasted tokens, use `--mirror`, transfer private refs, enable Pages, publish packages or create a GitHub Project as a side effect. Repository rules/private vulnerability reporting and the first hosted CI run are verified then; hosted-only evidence stays pending until observed.

## Validation

These boxes describe future implementation/release evidence. None is satisfied merely by authoring this plan or by the pre-refactor baseline.

- [x] Proposed public-release spec accepted; intended tracked/untracked source included and unrelated changes preserved.
- [x] Shared formatter/containment and CLI extractions complete with every caller/test migrated and no compatibility leftovers.
- [x] Complete-payload preservation, workspace-global single-use approval, full-state verification, no-op, truthful receipts, unrelated-drift preservation and cleanup-uncertain recovery behavior remain enforced.
- [x] Filing decisions/fingerprint verification and research freeze/local-only/privacy contracts remain unchanged; distinct I/O policies stay explicit.
- [x] Full unittest suite and complete explicit Ruff lint/format scope pass on the final candidate and separate export.
- [x] External-cwd CLI invocation, synthetic matrix/package smoke, overwrite/change refusal and required skill resources work from the export without the original checkout.
- [x] All public files, links, synthetic fixtures and publication metadata receive semantic review; local credential scan has no unresolved finding; detailed reports stay private.
- [x] License/provenance/notices and an operational private vulnerability route are resolved by the rights holder/owner.
- [x] CI is synthetic-only, least-privilege and SHA-pinned; no private data, unsafe PR trigger, self-hosted tax runner, upstream download or automatic release action.
- [x] Independent safety review has no unresolved critical/high issue; historical and unperformed live/agent/hosted checks are labeled accurately.
- [x] Private final inventory/digest binds the exact approved export; original repository/history/evidence remains unchanged by export.
- [x] No upload, remote/project creation, visibility change, local installation, production action or filing permission is inferred from plan execution or authentication.

## Risks / unknowns

- **Publication exposure:** Narrative context and Git history have not been fully audited. A fresh export removes inherited history exposure but still requires semantic review of its exact content and new commit metadata.
- **License/provenance:** MIT software and CC BY 4.0 original prose grants are present, with redistribution rights confirmed by the rights holder. Existing third-party terms remain controlling; the confirmation is not an independent legal ownership audit.
- **Untracked source:** Eleven nonignored untracked files were observed before this plan. HEAD-only worktrees/archives can silently lose existing functionality. Inventory and preserve them without exposing private files.
- **Safety-critical movement:** Location checks depend on checkout geometry and pre-write ordering. Keep the flat package, move code verbatim and retain refusal-before-artifact tests. A future installed distribution needs a separate contract.
- **Frozen study evidence:** Any package code change invalidates existing research freezes. Preserve historical artifacts and require a fresh run if research later resumes; never normalize or rewrite the freeze.
- **CI/platform evidence:** Runner availability and full action SHAs are resolved against official repositories at execution. Synthetic macOS CI is not proof that OpenTax 2.0.14 works on every macOS/Python version. Unsupported execution must continue to fail closed.
- **Reporting/screening limitations:** The concrete GitHub private-reporting route is enabled, but advisory submission and notification delivery were not tested. Local credential screening is bounded and has false negatives; its passing result is not absence-of-tax-data certification or a substitute for semantic review.
- **Public visibility is hard to reverse:** GitHub warns that removing exposed history cannot erase other clones/forks/cached references. Do the privacy gate before any upload, not after a private-to-public switch.

## Notes

Closeout evidence: 200 synthetic tests passed in the isolated implementation and again in the standalone export (8.134 and 8.391 seconds respectively). Complete explicit Ruff lint passed; final export formatting reported 41 files already formatted. The documented synthetic matrix/package smoke, external-cwd context/help, exact export import/resource/provenance resolution and real guard containment refusal before artifact/lock/ledger creation were exercised. The oversized valid-JSON regression was shown sensitive to bypassing only its 1 MiB input cap.

Independent code compliance, security and quality reviews identified no remaining actionable code issue after fixing the size-test false positive. Independent metadata review passed. Semantic publication review covered all 26 included Markdown documents; two medium findings in the new planning prose were corrected and rechecked. Source/test/skill review confirmed narrow synthetic-identifier examples rather than real return/model fixtures.

Both full license texts were checked against authoritative sources: MIT matched with only the contributor copyright substitution; CC BY 4.0 wording matched with line-wrap differences. Offline screening of the 73-file allowlist found no unresolved credential/private-path candidate after reviewing one exact negative-control assertion. Detailed scan results, baseline copies and byte inventories remain private and outside the export.

Twelve intended initially untracked files and fourteen new release files were explicitly indexed as part of 41 task-owned staged paths. Original-source drift checks passed, private-only material remained unchanged and excluded, and no nonignored untracked files remained. No local commit, history rewrite or source upload occurred. The empty public reporting destination has zero branches and API-confirmed private reporting enabled.

No private live-copy or local-agent evaluation, model inference, hosted CI run, test advisory or notification-delivery test was performed. Historical A-grade evidence remains historical. Only the separately reviewed source payload is eligible for a later explicitly authorized fresh-history upload; this closeout is not that authorization or a tax-readiness claim.

External references consulted for publication policy:

- [GitHub: Removing sensitive data from a repository](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository) — credential rotation and the limits/side effects of history removal.
- [GitHub Actions: Secure use reference](https://docs.github.com/en/actions/reference/security/secure-use) — least privileges, unsafe pull-request triggers, full-SHA action pinning and self-hosted runner risks.

## Follow-ups

Tracked as: a separately authorized source upload to the reviewed destination, followed by observing hosted CI and repository rules. Private live-copy/agent reevaluation requires its own bounded authorization if renewed live acceptance is desired. No calculation, suite-completion, installation or filing capability is represented as delivered by this refactor.
