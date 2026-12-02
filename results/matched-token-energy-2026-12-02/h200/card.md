# NVIDIA H200 · Retrospective allocation card

US-NC-1 · NORTH_AMERICA · 2026-12-02T12:40:20.697Z · Pod `7g6p2o7ifjf68r`

Loaded-model idle **115.32 W** over a nominal 15 seconds. One allocation. The packet contains no physical GPU UUID.

Qwen/Qwen2.5-0.5B at `060db6499f32faf8b98477b0a26969ef7d8b9987`, float16, PyTorch 2.9.1+cu130, CUDA 13.0, Transformers 4.46.3. Each sequence used a 128-token prompt and generated 512 tokens.

## Batch 1

| Metric | Repeat 1 | Repeats 2–8 | All 8 |
|---|---:|---:|---:|
| Gross request J/output token | 5.0858 | 1.4607 | 1.9138 |
| Lowest repeat J/output token | 5.0858 | 1.4482 | 1.4482 |
| Highest repeat J/output token | 5.0858 | 1.4823 | 5.0858 |
| Output tokens/s | 23.51 | 89.17 | 66.10 |
| Mean request W | 119.56 | 130.25 | 126.50 |
| Mean model TTFT (ms) | 23.85 | 16.83 | 17.71 |
| Inter-token p50 (ms) | 41.90 | 11.13 | 11.16 |
| Inter-token p95 (ms) | 42.43 | 11.43 | 41.94 |
| Longest inter-token interval (ms) | 290.63 | 20.88 | 290.63 |

## Batch 8

| Metric | Repeat 1 | Repeats 2–8 | All 8 |
|---|---:|---:|---:|
| Gross request J/output token | 0.6287 | 0.1982 | 0.2520 |
| Lowest repeat J/output token | 0.6287 | 0.1963 | 0.1963 |
| Highest repeat J/output token | 0.6287 | 0.2005 | 0.6287 |
| Output tokens/s | 195.24 | 714.42 | 536.19 |
| Mean request W | 122.74 | 141.59 | 135.12 |
| Mean model TTFT (ms) | 16.09 | 16.50 | 16.45 |
| Inter-token p50 (ms) | 42.13 | 11.17 | 11.18 |
| Inter-token p95 (ms) | 42.46 | 11.33 | 42.18 |
| Longest inter-token interval (ms) | 48.77 | 20.60 | 48.77 |

Full-request energy includes GPU idle draw and prefill. Ratios pool totals before division. TTFT averages one model-side first-token time per request. Inter-token percentiles use nearest rank across all adjacent step intervals in the column (511 per repeat, counted once per batch step). The middle column is a prespecified repeat subset for this replay; stabilization was not tested.

This historical packet covers inference. GEMM, NVLink, ECC history, KV tensor sizes and responsiveness have no observations in this bundle.

[Acquisition packet](evidence.json) · [Placement and SHA-256](placement.json) · [Machine-readable card](card.json)
