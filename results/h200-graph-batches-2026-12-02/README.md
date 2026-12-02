# Batch 1 versus batch 8 on one H200

One Runpod H200 in US-NC-1 ran Qwen2.5-0.5B and Qwen2.5-7B at both batch sizes. Both used the pinned FP16 checkpoints, PyTorch 2.9.1+cu130, CUDA 13.0, Transformers 4.46.3, SDPA and a static KV cache. Each lane received the same 128-token prompt. Each window measured 128 additional greedy decode steps after prefill. Graph capture and prefill are outside the timed window.

At batch 8, four windows per mode generated 4,096 output tokens in 512 batch steps. At batch 1 those windows generated 512 tokens. Elapsed ms/output token divides total wall time by all tokens emitted; each sequence waits a full decode step. The p95 column pools CUDA-event intervals across windows, counting one interval per step and excluding the first interval in each window. Gross energy includes GPU idle draw during decode. Gap totals sum time without a recorded kernel between the first kernel start and last kernel end in one separately profiled step. Tracing perturbs elapsed time.

The workload ran 0.5B before 7B and batch 8 before batch 1 within each model. Mode order was eager, graph, graph, eager twice. Fixed batch order and one allocation limit generalization. The batch-1 controls below were recaptured on this device. [Previous batch-1 allocation](../h200-graph-model-size-2026-12-02/README.md)

## Verified measurements

| Model | Batch | Mode | Output tokens/s | Elapsed ms/output token | p95 inter-token ms | GPU J/output token | Traced gaps ms/step | Traced kernels |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| 0.5B | 1 | eager | 92.98 | 10.755 | 10.881 | 1.3575 | 18.921 | 1063 |
| 0.5B | 1 | graph | 365.35 | 2.737 | 2.692 | 0.4054 | 0.481 | 1064 |
| 7B | 1 | eager | 77.01 | 12.986 | 13.185 | 2.9953 | 18.997 | 1347 |
| 7B | 1 | graph | 145.93 | 6.852 | 6.816 | 2.2632 | 0.613 | 1348 |
| 0.5B | 8 | eager | 727.39 | 1.375 | 11.582 | 0.1827 | 19.249 | 1063 |
| 0.5B | 8 | graph | 2594.97 | 0.385 | 3.046 | 0.0700 | 0.490 | 1064 |
| 7B | 8 | eager | 615.68 | 1.624 | 13.500 | 0.4199 | 20.734 | 1347 |
| 7B | 8 | graph | 975.28 | 1.025 | 8.144 | 0.3404 | 0.618 | 1348 |

At batch 8, replay saved 0.989 ms/output token on 0.5B and 0.599 ms/output token on 7B. Energy per output token fell 61.7% and 18.9% respectively. Increasing batch size raised aggregate throughput while slightly lengthening the graph-mode wait per sequence: p95 moved from 2.692 to 3.046 ms on 0.5B and from 6.816 to 8.144 ms on 7B.

## Evidence and replay

From the repo root, run `python results/compare_graph_batches.py results/h200-graph-batches-2026-12-02`. The verifier checks each on-pod SHA-256 inventory and confirms identical eager/replay outputs across every step, lane and repeat within its configuration. It verifies both model revisions, the shared device identity, pod, software versions and prompt. Each packet contains the raw counter boundaries, per-step timings, generated IDs and compressed profiler traces. [0.5B batch 8](batch-8/0.5B/) · [7B batch 8](batch-8/7B/) · [Batch 1 controls](batch-1/)

Runpod created the allocation at 19:48:58 UTC. All four packets were verified off-pod before deletion. Runpod returned HTTP 204 for deletion and HTTP 404 on read-back by 19:52:36 UTC. At $5.29/hour the estimated compute cost was $0.32.
