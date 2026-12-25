# Architecture and safety boundaries

This is a checkout-executed, standard-library-only Python project. It is not a replacement tax engine or a general AXI wrapper. The [public-release contract](../specs/public-release.md) preserves command names, flags, meaningful output, exit codes and private filesystem policies while separating command parsing from domain behavior.

## Layers

| Surface | Responsibility | Boundary |
| --- | --- | --- |
| `scripts/opentax-guard` → `opentax_axi/cli.py` | Checkout bootstrap, then guard argument parsing/dispatch | Explicit upstream context and exact approval; no ambient return selection |
| `scripts/filing-workflow` → `opentax_axi/filing_cli.py` | Checkout bootstrap, then preparation/package command dispatch | Read-only return/package domain; private derived artifacts only |
| `scripts/prose-study` → `opentax_axi/prose_cli.py` | Checkout bootstrap, then opt-in research command dispatch | Private research, paused for taxpayer data; not a guard/filing dependency |
| `scripts/synthetic-pipeline` → `opentax_axi/synthetic_cli.py` | Checkout bootstrap, then synthetic generation/run dispatch | Creates its own workspace; raw create/add only there, every later change through the guard |
| `scripts/live-guard-check` | Separate opt-in live-copy harness | Retains its script implementation; never part of ordinary synthetic verification |
| `opentax_axi/output.py` | Neutral shared output formatting | Does not import mutation orchestration merely to format a result |
| Flat safe core | JSON bounds, containment, private I/O, upstream client, guard and receipt mechanics | Existing focused modules; no second framework or compatibility layer |
| Filing/package domain | Matrix assessment, dated capability snapshot and selected-file hashing | Does not calculate tax, modify a return, export a package or authorize filing |
| Optional research modules | Private evidence/claim ledgers, review views and bounded local transport | Not a general agent runtime or proof of prose trust |

The launchers resolve their checkout package from their own location, so absolute-path invocation works from another current directory without installation or `PYTHONPATH`. Importable command modules own parsing/dispatch; neutral formatting and code-tree containment do not require importing the guard workflow. The safe core and domain modules remain flat rather than introducing new package hierarchies.

## Guard data flow

1. **Prepare:** explicit workspace/executable/return/entry and private patch → bounded reads of full state, entry listing and schema → complete original/candidate objects → exclusive-create private artifacts.
2. **Review:** caller checks evidence, context, executable identity and exact plan hash. A generated plan is not authorization.
3. **Apply:** reconstruct/revalidate the plan, reject drift, acquire cooperative exclusion and durably reserve workspace-global single-use approval → one complete-payload update, or no update for a no-op.
4. **Verify:** compare full expected return state and a separate entry listing. A successful upstream exit is insufficient.
5. **Failure:** typed recovery eligibility must establish safe process cleanup and unchanged non-target state/metadata. Otherwise stop with recovery required; never overwrite unrelated changes or recreate missing entries to force a pass. An unresolved ledger record refuses all further guard work in the workspace until `recover` settles it from the stored state.
6. **Report:** only the validated receipt's allowlisted status/verification metadata and bound plan hash may cross the shareable operational-status boundary. Plans, snapshots, upstream logs and raw model narratives remain private.

The supported upstream is **OpenTax 2.0.14 or 2.7.0** on macOS with `/usr/bin/sandbox-exec`. Upstream read commands cannot write; update commands can write only the selected return directory; all upstream subprocesses are network-denied. Output ingestion and owned process-group cleanup are bounded. Unsupported contracts fail closed.

The cooperative guard lock does not control raw upstream writers. There is no transactional CAS in the upstream store: require exclusive writers and no executable/code updates during an operation. A receipt is historical evidence, not a signature, tax correctness check or current-state guarantee. Recovery after interruption requires evidence and separate authorization; do not remove a stale lock or approval record by assumption.

## Distinct private-file policies

These policies deliberately remain separate:

- **Preparation artifacts:** private, exclusive-create files/directories; no silent replacement; artifacts and state workspaces excluded from code.
- **Research views:** private, replaceable derived views where the research contract permits it; never a reason to make operational plans replaceable.
- **Code/source containment:** reject operational artifacts in the checkout and keep copied live state outside source documents and code.
- **Selected-package containment:** manifests live outside the selected package; no writes into the package being reviewed.
- **Descriptor-relative package hashing:** separately protects the selected-file traversal/read boundary. Ordinary private-file helpers are not a substitute.

Package manifests bind exact selected paths, bytes, sizes and explicit opaque context. They are not atomic snapshots or completeness certificates; exclude concurrent writers. Matching a trusted manifest is not approval, transmission or acceptance.

## Capability and research limits

The filing matrix records supplied facts and reviewed classifications, not engine-derived correctness. Its eight federal/California TY2022–TY2025 rows start unknown and do not imply a filing obligation. The capability report is a dated deterministic snapshot, not a runtime probe; advertised, registered, observed and verified evidence remain distinct.

Research supports operational prose review, not tax-law conclusions. It remains **paused** for any workspace holding taxpayer data; an owner-requested run on a synthetic-pipeline workspace is the one exception ([prose trust](../specs/prose-trust.md#authorization)). Refactoring changes code provenance and invalidates previous study freezes; there is no automatic resumption, holdout reuse or renewed factual-accuracy claim. Any future study needs separately approved scope and newly valid provenance, local-only bounded transport, development/holdout separation and independent judgments. Unreviewed candidates remain pending, not passing.

Four candidate skills are present, but neither their presence nor the dated source-entry A rubric establishes acceptance of the unfinished six-skill suite or a general wrapper. Live-copy checks were rerun on synthetic returns on [2026-12-24](evaluations/2026-12-24-guard-interlock.md); agent evaluations were not. See the [historical summaries](evaluations/2026-10-16-guard-acceptance.md), [filing guide](filing-workflow.md) and [prose review guide](prose-review-guide.md).

## Review and release

Development uses generic synthetic fixtures only. Bounded local credential-pattern screening can miss secrets and cannot certify absence of tax information; separate semantic privacy/provenance review is required for every exported file and exact bytes. Ignore rules and passing tests are not privacy clearance. Do not include private reports, paths, identifiers or historical permissions in public evidence.

[CONTRIBUTING.md](../CONTRIBUTING.md) defines specs-first work and approval gates. [LICENSING.md](../LICENSING.md) scopes MIT original software, CC BY 4.0 original prose/security-policy text, and retained third-party exceptions. The [security policy](../SECURITY.md) must provide a usable private route before publication; this architecture document does not resolve that release gate.
