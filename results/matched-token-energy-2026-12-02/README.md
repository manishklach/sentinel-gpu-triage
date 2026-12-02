# Matched-stack H200 and B300 SXM6 AC inference energy

Each Runpod placement ran the same PyTorch 2.9.1+cu130, CUDA 13.0, Transformers 4.46.3 and FP16 Qwen2.5-0.5B checkpoint. Each of eight repeats used batches 1 and 8 in alternating order, a 128-token prompt, and 512 greedy output tokens per sequence. There were 36,864 generated tokens per GPU. The loaded-model idle reference spans 15 seconds. Results include instrumentation from CUDA token events and the native NVML sampler.

| GPU | Batch | Gross request J/token | Repeat min–max | Tokens/s | Mean request W | Mean model TTFT ms | Mean decode step ms | GPU ITL p50 / p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| NVIDIA H200 | 1 | 1.9138 | 1.4482–5.0858 | 66.10 | 126.50 | 17.71 | 15.12 | 11.16 / 41.94 |
| NVIDIA H200 | 8 | 0.2520 | 0.1963–0.6287 | 536.19 | 135.12 | 16.45 | 14.92 | 11.18 / 42.18 |
| NVIDIA B300 SXM6 AC | 1 | 2.2560 | 2.1595–2.5193 | 89.18 | 201.19 | 15.84 | 11.20 | 10.73 / 12.18 |
| NVIDIA B300 SXM6 AC | 8 | 0.2925 | 0.2861–0.2970 | 727.74 | 212.84 | 15.06 | 10.99 | 10.77 / 12.13 |

- NVIDIA H200 loaded idle averaged **115.32 W**. Runpod data center: US-NC-1. [Evidence](h200/evidence.json) · [Energy](h200/summary.json) · [Latency and utilization](h200/performance.json) · [Placement and digest](h200/placement.json)
- NVIDIA B300 SXM6 AC loaded idle averaged **188.61 W**. Runpod data center: US-WA-2. [Evidence](b300-ac/evidence.json) · [Energy](b300-ac/summary.json) · [Latency and utilization](b300-ac/performance.json) · [Placement and digest](b300-ac/placement.json)

J/token pools full-request GPU energy and generated tokens, including the first token and baseline draw. TTFT starts at model execution and excludes client and queue time. Each ITL distribution pools 4,088 adjacent token-ready intervals at the given batch size. Eight within-placement repeats characterize run variation. Each GPU has one placement.

From the repository root, run `python results/summarize_token_energy.py PATH/evidence.json --sha256 DIGEST` and `python results/inference_performance.py PATH/evidence.json`. Both archived summaries were independently recomputed from their packets. The acquisition source is commit `e8d2308aa3d9d652e9eada68d3ad8b1329750d9e`.

The first H200 repeat at each batch size was unusually expensive despite the benchmark warm-up (5.086 and 0.629 J/token). Across repeats 2–8 the corresponding ranges were 1.448–1.482 and 0.196–0.200 J/token. The primary results include all eight repeats. The packet establishes the timing variation, but its cause remains unresolved.

Runpod initially accepted an AC request and provisioned a device reporting SXM6 PC. Identity verification rejected that attempt. The successful US-WA-2 retry checked the device name before inference. All three trial pods were terminated and verified absent. Estimated GPU compute across the three allocations was about $1.90 at the quoted hourly rates.

## Retrospective allocation cards

[H200 card](h200/card.md) · [B300 SXM6 AC card](b300-ac/card.md). Both show repeat 1, repeats 2–8 and all eight side by side for each batch. Rebuild from the repository root with `python results/build_allocation_cards.py`, then run `python results/verify_allocation_cards.py`. The second script independently computes the metrics from the raw packets using SQLite aggregates and window functions and checks both published formats.
