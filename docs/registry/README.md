# GPU Lottery registry

Three independently replayed Runpod allocations are available. Open the [sortable index](index.html) locally, or [download the self-contained HTML](https://raw.githubusercontent.com/manishklach/sentinel-telemetry/main/docs/registry/index.html) and open the saved file. The [downloadable JSON dataset](https://raw.githubusercontent.com/manishklach/sentinel-telemetry/main/docs/registry/registry.json) includes the full cards, provenance, repeat sets, evidence links and [exclusions log](exclusions.json).

| Allocation | Capture | Data center | Raw inference packet |
|---|---|---|---|
| [H200](../../results/matched-token-energy-2026-12-02/h200/card.md) | Retrospective | US-NC-1 | [Evidence](../../results/matched-token-energy-2026-12-02/h200/evidence.json) |
| [B300 SXM6 AC](../../results/matched-token-energy-2026-12-02/b300-ac/card.md) | Retrospective | US-WA-2 | [Evidence](../../results/matched-token-energy-2026-12-02/b300-ac/evidence.json) |
| [L40S](../../results/l40s-dress-rehearsal-2026-12-02/card.md) | Live dress rehearsal | OC-AU-1 | [Evidence](../../results/l40s-dress-rehearsal-2026-12-02/evidence.json) |

The index opens in acquisition order. Sort by a column heading to compare the batch-8 measurements from repeats 2–8. Each card also shows repeat 1 and all eight repeats. Only the L40S card has an archived price-derived cost field. Every model currently has one allocation.

From the repository root, run `python results/build_registry.py --check` to replay all three source cards and check that the committed HTML and JSON match the source data. After an intentional source update, run the same command without `--check` to regenerate both files. Source URLs in the dataset are pinned to the reviewed evidence revision.
