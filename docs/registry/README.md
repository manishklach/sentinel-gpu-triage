# GPU Lottery registry

Five inference cards and five native diagnostic packets are available. Open the [sortable index](index.html) locally, or [download the self-contained HTML](https://raw.githubusercontent.com/manishklach/sentinel-telemetry/main/docs/registry/index.html) and open the saved file. The [downloadable JSON dataset](https://raw.githubusercontent.com/manishklach/sentinel-telemetry/main/docs/registry/registry.json) includes the full cards, provenance, repeat sets, evidence links and [exclusions log](exclusions.json).

| Allocation | Capture | Data center | Raw inference packet |
|---|---|---|---|
| [H200](../../results/matched-token-energy-2026-12-02/h200/card.md) | Retrospective | US-NC-1 | [Evidence](../../results/matched-token-energy-2026-12-02/h200/evidence.json) |
| [B300 SXM6 AC](../../results/matched-token-energy-2026-12-02/b300-ac/card.md) | Retrospective | US-WA-2 | [Evidence](../../results/matched-token-energy-2026-12-02/b300-ac/evidence.json) |
| [L40S](../../results/l40s-dress-rehearsal-2026-12-02/card.md) | Live dress rehearsal | OC-AU-1 | [Evidence](../../results/l40s-dress-rehearsal-2026-12-02/evidence.json) |
| [H200 A](../../results/h200-lottery-pilot-2026-12-02/gpu-a/card.md) | Live pilot | US-NC-1 | [Evidence](../../results/h200-lottery-pilot-2026-12-02/gpu-a/evidence.json) |
| [H200 B](../../results/h200-lottery-pilot-2026-12-02/gpu-b/card.md) | Live pilot | US-GA-2 | [Evidence](../../results/h200-lottery-pilot-2026-12-02/gpu-b/evidence.json) |

The index opens in acquisition order. Sort by a column heading to compare the batch-8 measurements from repeats 2–8. Each card also shows repeat 1 and all eight repeats. The live cards include price-derived workload costs. The two distinct H200 pilot allocations share the frozen protocol. [Matched comparison](../../results/h200-lottery-pilot-2026-12-02/comparison.md)

From the repository root, run `python results/build_registry.py --check` to replay all five source cards and check that the committed HTML and JSON match the source data. After an intentional source update, run the same command without `--check` to regenerate both files. Source URLs in the dataset are pinned to the reviewed evidence revision.

## Native diagnostic allocations

The registry also includes three standalone diagnostic allocations plus native C packets from the two H200 pilot cards. Open the native diagnostics table in the sortable index for kernel times, each ECC counter and kernel-ring visibility. The downloadable JSON includes the before and after snapshots, the log result, placement metadata and pinned evidence URLs for each rental. [Timing and availability graphs](../blog/ten-microseconds.md) · [A40 evidence](../../results/native-a40-2026-12-02/bundle/) · [H200 evidence](../../results/native-h200-b300-2026-12-02/h200/bundle/) · [B300 AC evidence](../../results/native-h200-b300-2026-12-02/b300-ac/bundle/)
