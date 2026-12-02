# NVIDIA B300 SXM6 AC · Retrospective allocation card

US-WA-2 · NORTH_AMERICA · 2026-12-02T12:46:11.438Z · Pod `s0wtd3eyfcda3g`

Loaded-model idle **188.61 W** over a nominal 15 seconds. One allocation. The packet contains no physical GPU UUID.

Qwen/Qwen2.5-0.5B at `060db6499f32faf8b98477b0a26969ef7d8b9987`, float16, PyTorch 2.9.1+cu130, CUDA 13.0, Transformers 4.46.3. Each sequence used a 128-token prompt and generated 512 tokens.

## Batch 1

| Metric | Repeat 1 | Repeats 2–8 | All 8 |
|---|---:|---:|---:|
| Gross request J/output token | 2.5193 | 2.2184 | 2.2560 |
| Lowest repeat J/output token | 2.5193 | 2.1595 | 2.1595 |
| Highest repeat J/output token | 2.5193 | 2.2736 | 2.5193 |
| Output tokens/s | 78.79 | 90.89 | 89.18 |
| Mean request W | 198.49 | 201.64 | 201.19 |
| Mean model TTFT (ms) | 17.48 | 15.61 | 15.84 |
| Inter-token p50 (ms) | 10.69 | 10.74 | 10.73 |
| Inter-token p95 (ms) | 12.34 | 12.17 | 12.18 |
| Longest inter-token interval (ms) | 845.82 | 31.15 | 845.82 |

## Batch 8

| Metric | Repeat 1 | Repeats 2–8 | All 8 |
|---|---:|---:|---:|
| Gross request J/output token | 0.2953 | 0.2921 | 0.2925 |
| Lowest repeat J/output token | 0.2953 | 0.2861 | 0.2861 |
| Highest repeat J/output token | 0.2953 | 0.2970 | 0.2970 |
| Output tokens/s | 721.63 | 728.62 | 727.74 |
| Mean request W | 213.11 | 212.80 | 212.84 |
| Mean model TTFT (ms) | 15.14 | 15.05 | 15.06 |
| Inter-token p50 (ms) | 10.78 | 10.77 | 10.77 |
| Inter-token p95 (ms) | 12.23 | 12.13 | 12.13 |
| Longest inter-token interval (ms) | 31.07 | 30.17 | 31.07 |

Full-request energy includes GPU idle draw and prefill. Ratios pool totals before division. TTFT averages one model-side first-token time per request. Inter-token percentiles use nearest rank across all adjacent step intervals in the column (511 per repeat, counted once per batch step). The middle column is a prespecified repeat subset for this replay; stabilization was not tested.

This historical packet covers inference. GEMM, NVLink, ECC history, KV tensor sizes and responsiveness have no observations in this bundle.

[Acquisition packet](evidence.json) · [Placement and SHA-256](placement.json) · [Machine-readable card](card.json)
