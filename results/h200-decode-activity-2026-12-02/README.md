# H200 SM activity and HBM bandwidth during decode

One Runpod H200 SXM in US-NC-1 ran the pinned FP16 Qwen2.5-0.5B and 7B checkpoints with a static KV cache at batches 1 and 8. The four untraced 128-step windows per mode use the same prompts, output checks and eager/graph ordering as the [batch-size trial](../h200-graph-batches-2026-12-02/README.md). Each configuration also recorded one separate instrumented decode step per mode. Its gap column sums intervals between kernels inside the first-to-last kernel span.

## What the counters measure

GPM metric 2 reports the percentage of streaming multiprocessors that were busy. GPM metric 10 reports the percentage of theoretical DRAM bandwidth used. The collector took paired device samples around each synchronized decode window and requested both metrics together. Values below are means weighted by the duration of the four GPM windows. The archived NVML GPU- and memory-utilization histories have different definitions and are excluded from those means. [NVIDIA GPM metric definitions](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlGpmEnums.html)

The estimated decimal GB/s column scales the measured GPM percentage by NVIDIA's published H200 SXM peak of 4,800 GB/s. Direct read and write byte counters were inaccessible: Nsight Compute returned ERR_NVGPUCTRPERM on the allocation and the local DCGM host engine was unreachable. The estimate combines directions and assumes the GPM theoretical peak corresponds to the published SKU rating. [Permission evidence](profiling.txt) · [NVIDIA H200 SXM specifications](https://docs.nvidia.com/reference-architectures/hgx-ai-factory-h100-h200-b200/components)

## Results

| Model | Batch | Mode | SM busy % | DRAM BW % | Estimated GB/s | Traced gaps ms/step |
|---|---:|---|---:|---:|---:|---:|
| 0.5B | 1 | eager | 4.39 | 1.93 | 92.8 | 22.238 |
| 0.5B | 1 | graph | 15.90 | 6.94 | 333.3 | 0.473 |
| 0.5B | 8 | eager | 6.38 | 2.17 | 104.3 | 18.690 |
| 0.5B | 8 | graph | 19.45 | 6.61 | 317.3 | 0.469 |
| 7B | 1 | eager | 21.86 | 22.22 | 1066.7 | 23.888 |
| 7B | 1 | graph | 41.50 | 41.48 | 1991.2 | 0.598 |
| 7B | 8 | eager | 32.78 | 23.63 | 1134.1 | 17.507 |
| 7B | 8 | graph | 52.47 | 37.62 | 1805.6 | 0.599 |

Graph replay shortened the traced gaps and raised both measured GPM percentages in all four paired configurations. On 7B at batch 8, 52.47% of SMs were busy on average and DRAM reached 37.62% of theoretical bandwidth during graph decode. The counter windows and traced steps are separate executions. They support a comparison across execution modes; they cannot attribute a particular gap to an individual memory stall.

## Copy cross-check and limits

Two 8,192-copy trials each copied a 256 MiB GPU buffer, synchronized at the boundaries, and checked destination equality. Counting one payload read and one write per copy gave 4,204.0 and 4,204.4 GB/s. Applying the nameplate scaling to the GPM observations gave 3,662.6 and 4,174.2 GB/s respectively (12.9% and 0.7% lower). Idle measured 0.01% DRAM bandwidth. The variation limits the precision of absolute GB/s estimates; no copy-derived correction was applied. Device-wide sample boundaries and hardware update cadence can matter for short windows. [Raw calibration observations](calibration.json)

## Replay and acquisition

From the repository root, run `python results/verify_decode_activity.py results/h200-decode-activity-2026-12-02`. It replays the four original decode packets, checks their shared physical-device digest, stack, prompt, model revisions, output token equivalence, traces and SHA-256 inventories, then checks the GPM statuses, percentages and both supplemental hashes. To collect each configuration, use the graph decode runner with `--activity` and install `nvidia-ml-py` on the pod. The archived 0.5B batch-8 packet was reacquired after all profiler access probes finished to isolate its measurements. [Batch 1 packets](batch-1/) · [Batch 8 packets](batch-8/)

Runpod created the H200 at 19:57:44 UTC on 2026-12-02. All four packets and the calibration were verified off-pod before termination. Runpod returned 204 for deletion and 404 for read-back by 20:04:04 UTC. At $5.29/hour the estimated compute charge for the allocation was $0.56.
