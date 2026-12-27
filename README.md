# OpenTax AXI workflow helpers

Local, zero-runtime-dependency Python helpers for guarded existing-entry updates and read-only filing preparation. **Not a tax engine, IRS filing client, tax-law opinion, or AXI-certified general wrapper.** Four candidate workflow skills are included; the broader six-skill suite and general wrapper remain unfinished. Optional operational-prose research is paused for taxpayer data; its one completed run used a single synthetic household and still awaits human review. It is not a filing prerequisite.

## Requirements and checkout execution

- Python 3.11+; runtime uses only the standard library.
- Guarded upstream operations require macOS with `/usr/bin/sandbox-exec` and an explicitly selected OpenTax executable of a supported version: **2.0.14** or **2.7.0**. Both passed the live-copy check on synthetic returns on [2026-12-24](docs/evaluations/2026-12-24-guard-interlock.md). Unsupported versions/platforms fail closed; the project does not install or update OpenTax.
- Explicit private workspace/return/entry context and exclusive writer access. Do not run concurrent raw OpenTax writers or change the executable/code during an operation. The upstream store has no transactional compare-and-swap (CAS).

No package installation, global skill installation, `PYTHONPATH`, network service or hook is required. Set `CHECKOUT` to the absolute path of a reviewed checkout; its launchers resolve the package independently of the current working directory:

```bash
python3 "$CHECKOUT/scripts/opentax-guard" --help
python3 "$CHECKOUT/scripts/filing-workflow" --help
python3 "$CHECKOUT/scripts/prose-study" --help
python3 "$CHECKOUT/scripts/synthetic-pipeline" --help
python3 "$CHECKOUT/scripts/live-guard-check" --help
```

Help is not permission to run live-copy tests or model inference. See [architecture](docs/architecture.md), [contributing](CONTRIBUTING.md), and the [release contract](specs/public-release.md).

## Guarded update workflow

1. Establish the correct workspace, return/year, source identity and existing entry. A matching source needs **no write**. Unknown is not zero.
2. Put a permission-restricted patch JSON outside this checkout, containing only explicitly authorized changes to existing fields. Never place tax data in the repository. Supply a patch object, not an entry envelope or a replacement payload.
3. Prepare a new private plan:

```bash
umask 077
python3 "$CHECKOUT/scripts/opentax-guard" prepare \
  --workspace "$PRIVATE_WORKSPACE" --binary "$OPENTAX_BINARY" \
  --return-id "$RETURN_ID" --entry-id "$ENTRY_ID" \
  --patch-file "$PRIVATE_PATCH_FILE" --artifacts "$NEW_PRIVATE_PLAN_DIR"
```

4. Review the complete before/candidate state, source evidence, explicit context and executable fingerprint. `--approve` binds exact-plan approval; it does not infer permission to operate on a return.
5. Apply only the reviewed plan hash and inspect the validated receipt:

```bash
python3 "$CHECKOUT/scripts/opentax-guard" apply --plan "$PRIVATE_PLAN" --approve "$APPROVED_SHA256"
python3 "$CHECKOUT/scripts/opentax-guard" receipt --plan "$PRIVATE_PLAN"
```

The guard derives a **complete fields object** from stored state and the patch. Nested object patches preserve siblings; array edits, new fields, deletion and container-shape changes are unsupported. Numbers compare by value (`50000.0` is `50000`). For private input and artifact paths, root-installed system aliases such as macOS `/tmp` are accepted and any other symlink component is refused. Workspace and executable paths are resolved to their real location. It rejects stale state, changed executables, null patches, scalar type changes, replacement of stored nulls, duplicate JSON keys, nonfinite numbers, symlinked/nonprivate artifacts, reused approvals and overlapping cooperative guard writers. It verifies the full return state and a separate entry listing, not just the changed value. Upstream reads are write-denied; updates are confined to the selected return directory; upstream subprocesses are network-denied. Streaming output and owned subprocess cleanup are bounded.

Prepare/apply artifacts are private and exclusive-create, outside the code tree. State workspaces inside the checkout are refused before locks or ledger writes. Approval is single-use across moved/copied plans through a private workspace-global consumption ledger. Never delete ledger records to reuse approval. A cooperative guard lock cannot coordinate raw CLI writers: **exclusive writer operation is mandatory, not an atomicity guarantee**. Positional upstream JSON can be visible to local process inspectors; avoid shared/untrusted machines, shell tracing and echoed payloads.

Compact TOON output uses exit 0 for successful prepare, verified apply/no-op or a settled recovery, 1 for operational failure and 2 for usage errors. Only the validated receipt reporter is a shareable operational-status channel; preparation/read streams, plans, raw logs and model narratives remain private. A historical receipt does not certify current state after later edits. See the complete [guard contract](specs/guarded-updates.md).

### Failure and recovery

- `applied_verified` / `noop_verified`: mechanical outcome established, not tax correctness or filing readiness.
- `failed_unchanged`: failed operation with original state verified.
- `failed_rolled_back`: failed operation with verified recovery; **not requested-change success**.
- `recovery_required` / `in_progress`: outcome not established. Every further `prepare` and `apply` in that workspace is refused with `UNRESOLVED_APPLY` until it is recovered; never guess success.
- `accepted_unverified`: the owner kept the current state after review; nothing was verified.

A failing apply rolls back by itself only when typed evidence establishes safe process cleanup and unchanged metadata/non-target inputs. Missing entries or unrelated drift are not overwritten/recreated. After interruption, inspect the captured state, then settle the plan:

```bash
python3 "$CHECKOUT/scripts/opentax-guard" recover --plan "$PRIVATE_PLAN" --approve "$APPROVED_SHA256"
```

This compares the stored return with the plan. It settles a change that landed or never started without writing. Otherwise it refuses, and the owner reviews the stored `return.json` and notes the hash that `shasum -a 256 return.json` prints during that review:

- Only the target entry differs (`RESTORE_NOT_APPROVED`): `--restore STATE_SHA256` writes the original entry back and keeps a private copy of what it replaced. The entry may hold a later edit, so check before approving.
- Anything else differs (`UNRELATED_DRIFT`): the guard never writes. `--accept-current STATE_SHA256` keeps those exact bytes as unverified.

Pass the noted value; computing the hash inside the command would accept a change made after the review.
Exit 0 means the interlock is cleared, not that the requested change succeeded: read `outcome`.

The guard lock is released once the guard and any upstream writer it started have exited, so a killed guard leaves no stale lock and `WORKSPACE_BUSY` means a holder is still alive. A non-empty lock file written by an earlier guard version is refused (`STALE_LOCK_REQUIRES_RECOVERY`) until it is reviewed and removed under that approval. Never replay a consumed plan. Add/delete, exports, signing, payment and submission remain outside guard coverage.

## Read-only filing and package review

[`scripts/filing-workflow`](docs/filing-workflow.md) provides an all-unknown planning matrix, queue assessment, offline private HTML, dated capability evidence and selected-file package capture/verification. It does not calculate tax, modify returns, export a package, approve a position, sign, transmit or pay. A matching package fingerprint proves selected bytes/context match a trusted manifest, not completeness, human approval or filing readiness.

The eight federal/California TY2022–TY2025 combinations are planning placeholders, not a finding that any particular return exists or is required. All eight end-to-end combinations remain unverified in the [2026-10-16 capability assessment](docs/evaluations/2026-10-16-capabilities.md). Unsupported scope calls for a verified year/jurisdiction-specific route or focused qualified review, not fabricated support or indefinite paralysis.

## Synthetic household pipeline

[`scripts/synthetic-pipeline`](docs/synthetic-pipeline.md) generates two illustrative households—a wage earner and a small business owner—seeds them into a workspace it creates, and runs the guard, package review and filing queue over them. Identifiers use never-issued ranges, so the returns cannot match a person and upstream e-file identity rules reject them. It never opens an existing workspace, checks no tax figure, and files nothing.

```bash
python3 "$CHECKOUT/scripts/synthetic-pipeline" run \
  --binary "$OPENTAX_BINARY" --output "$NEW_PRIVATE_RUN_DIR"
```

## Candidate skills and paused research

The four repository candidates are:

- [`opentax-source-entry-axi`](skills/opentax-source-entry-axi/SKILL.md): source reconciliation and guarded existing-entry changes.
- [`opentax-filing-captain-axi`](skills/opentax-filing-captain-axi/SKILL.md): bounded preparation routing.
- [`opentax-validation-axi`](skills/opentax-validation-axi/SKILL.md): distinguish sources, schema, calculations and review.
- [`opentax-package-review-axi`](skills/opentax-package-review-axi/SKILL.md): exact-package review boundaries.

Repository presence does not establish fresh behavior acceptance or global installation. Node-mapper and crypto-loss guidance are part of the unfinished broader design, not additional delivered candidate directories. No installer or hook is supplied by this release; skill replacement requires separate explicit approval and a verified backup.

Optional [`scripts/prose-study`](docs/prose-review-guide.md) supports private operational-report research. It is not on the guard or filing command path. Research remains **paused for any workspace holding taxpayer data**: code changes invalidate earlier study freezes, and no study resumption or model inference is authorized by shipping the source. A run on a workspace created by the [synthetic pipeline](docs/synthetic-pipeline.md) is allowed when the owner asks for it; its result stays "trust not established" until independent human reviews are imported. Previously frozen evidence cannot certify changed code. Loopback-only transport, holdout separation and independent review remain necessary if a future study is separately approved.

## Development and evidence

Use only generic synthetic fixtures and isolated temporary directories. Never use a real workspace, taxpayer document, operational plan, private HTML or raw model/command report as a public fixture or issue attachment. See [CONTRIBUTING.md](CONTRIBUTING.md) for privacy review and approval gates.

From the checkout root, the complete local verification commands are:

```bash
python3 -W error::ResourceWarning -m unittest discover -s tests -v
ruff check opentax_axi tests scripts/opentax-guard scripts/live-guard-check scripts/filing-workflow scripts/prose-study scripts/synthetic-pipeline
ruff format --check opentax_axi tests scripts/opentax-guard scripts/live-guard-check scripts/filing-workflow scripts/prose-study scripts/synthetic-pipeline
```

Ruff is an optional development tool, not a runtime dependency; do not install/update tools without approval. These commands are instructions, not a claim they were run for this documentation change.

[Historical guard acceptance](docs/evaluations/2026-10-16-guard-acceptance.md) records the dated A rubric, 86 automated tests, 22 live-copy checks, agent failures and separately labeled replays. The [earlier behavior trial](docs/evaluations/2026-10-15-live-skill-behavior.md) retains its failing preservation result. The [2026-12-24 record](docs/evaluations/2026-12-24-guard-interlock.md) covers live-copy checks of the interlock with both supported OpenTax versions, on synthetic returns only. **Agent evaluations have not been rerun since October.** Historical grades/counts do not certify the current revision, tax coverage, independent model reliability or a completed suite. Public summaries are publication-sanitized; underlying private evidence is not part of this checkout.

## Licensing and publication

Original software is MIT-licensed; original documentation, including security-policy prose, is CC BY 4.0. Executable code remains MIT even when embedded in documentation. Existing third-party exceptions and attribution remain in force; see [LICENSING.md](LICENSING.md). Licensing never permits disclosure of private evidence.

Follow [SECURITY.md](SECURITY.md) for private vulnerability reporting; never put taxpayer data or raw evidence in public reports. If a usable private route is unavailable, hold the sensitive report and publication rather than disclose publicly; this README does not certify that release gate as resolved. A reviewed checkout is not publication approval. Installation, updates, hooks, remote creation, upload and release publication require separate explicit approval and the [release gates](specs/public-release.md#release-gates).
