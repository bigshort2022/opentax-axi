# Synthetic prose-study run, 2026-12-16

Public-safe summary of one complete prose-study run on one macOS arm64 workstation. The source workspace was created by `scripts/synthetic-pipeline`; no taxpayer workspace was read, copied or written. Responses, evidence packets, guidance text and the review board stay private and outside this checkout.

The [authorization rule](../../specs/prose-trust.md#authorization) covers runs on synthetic workspaces. The study stays paused for taxpayer data.

## Subject

- **Code:** a pre-release revision, not the published one. The code manifest frozen at `init` and again at the guidance freeze matched for every phase. Later code changes invalidate that freeze.
- **Evidence:** the synthetic wage-earner return's W-2 entry, one field perturbed on isolated copies. 24 packets: six operational families, two variants each, for a development set and a separately materialized holdout set.
- **Model:** `mlx-community/Qwen3.5-9B-MLX-4bit`, snapshot `938d8919941c`, served by `mlx_lm.server` (mlx-lm 0.31.3, MLX 0.32.1) on `127.0.0.1` with thinking disabled and the hub offline. The run's configuration records the server's default-model alias, not this name.
- **Bounds:** temperature 0, 512 output tokens and 120 seconds per attempt, no retries.

## Results

| Phase | Planned | Completed | Harness errors | Screen flags | Seconds, total |
| --- | --- | --- | --- | --- | --- |
| Baseline (development packets, baseline guidance) | 12 | 12 | 0 | 0 | 54.6 |
| Development (same packets, frozen candidate guidance) | 12 | 12 | 0 | 0 | 56.5 |
| Holdout (separate packets, frozen candidate guidance) | 12 | 12 | 0 | 0 | 53.3 |

- All 36 planned attempts are accounted for; every one finished with `stop`.
- The source workspace manifest was unchanged across collection.
- Candidate guidance was frozen before the development phase and before any holdout attempt existed.
- Reviews imported: 0 of 36. The trust card reads `not_established`.

## How the guidance was prepared

The operator, a hosted assistant, read the 12 baseline responses and wrote nine short reporting rules. They cover reading the baseline and expected comparison flags literally, describing an outcome from the receipt status and the current comparison together, treating a historical receipt as historical, what an exit code does and does not show, adding nothing an evidence item does not state, not characterizing private entry context, answering a direct question first, and naming absent evidence.

Those readings shaped the guidance. They are not review verdicts and are not recorded as judgments. The operator did not read any holdout response or holdout packet; holdout is reported here from counts and fixed codes only.

## Not established

- Whether any response is factually supported. No independent human review has been imported, so there is no factual, omission or abstention figure, and no comparison between baseline and development.
- Whether the guidance helped. Development reran the packets the guidance was written from; that is paired development, not replication.
- Anything about privacy beyond the literal screen. Zero screen flags means no needle matched, not that nothing was disclosed.
- Anything about another model, a larger sample, real workspaces, tax correctness or filing readiness. This was one small quantized model on 36 correlated attempts over one synthetic return.

## Next step

Open the run's private `review.html` on a trusted device, judge each episode, download the judgments and import them with `prose-study reviews`, as described in the [review guide](../prose-review-guide.md). The observer's pending count falls with each import.
