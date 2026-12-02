# NVIDIA L40S · Dress rehearsal allocation card

OC-AU-1 · OCEANIA · 2026-12-02T17:21:23.266Z · Pod `yzdcvs809ltato`

Loaded-model idle **106.45 W** over a nominal 15 seconds. One allocation. The public bundle uses an allocation-scoped GPU alias.

Qwen/Qwen2.5-0.5B at `060db6499f32faf8b98477b0a26969ef7d8b9987`, float16, PyTorch 2.9.1+cu130, CUDA 13.0, Transformers 4.46.3. Each sequence used a 128-token prompt and generated 512 tokens.

## Batch 1

| Metric | Repeat 1 | Repeats 2–8 | All 8 |
|---|---:|---:|---:|
| Gross request J/output token | 1.5057 | 1.5176 | 1.5161 |
| Lowest repeat J/output token | 1.5057 | 1.4977 | 1.4977 |
| Highest repeat J/output token | 1.5057 | 1.5458 | 1.5458 |
| Output tokens/s | 89.69 | 92.28 | 91.94 |
| Mean request W | 135.05 | 140.03 | 139.40 |
| Mean model TTFT (ms) | 18.93 | 17.24 | 17.45 |
| Inter-token p50 (ms) | 11.01 | 10.53 | 10.58 |
| Inter-token p95 (ms) | 11.76 | 12.42 | 12.36 |
| Longest inter-token interval (ms) | 19.65 | 22.45 | 22.45 |

## Batch 8

| Metric | Repeat 1 | Repeats 2–8 | All 8 |
|---|---:|---:|---:|
| Gross request J/output token | 0.2078 | 0.2055 | 0.2058 |
| Lowest repeat J/output token | 0.2078 | 0.2034 | 0.2034 |
| Highest repeat J/output token | 0.2078 | 0.2091 | 0.2091 |
| Output tokens/s | 682.70 | 706.62 | 703.54 |
| Mean request W | 141.85 | 145.19 | 144.76 |
| Mean model TTFT (ms) | 16.88 | 17.64 | 17.55 |
| Inter-token p50 (ms) | 11.47 | 10.92 | 11.00 |
| Inter-token p95 (ms) | 13.16 | 12.99 | 13.00 |
| Longest inter-token interval (ms) | 22.12 | 18.22 | 22.12 |

Full-request energy includes GPU idle draw and prefill. Ratios pool totals before division. TTFT averages one model-side first-token time per request. Inter-token percentiles use nearest rank across all adjacent step intervals in the column (511 per repeat, counted once per batch step). The middle column is a prespecified repeat subset for this replay; stabilization was not tested.

Additional workload and diagnostic fields appear below.

[Acquisition packet](evidence.json) · [Placement and SHA-256](placement.json) · [Machine-readable card](card.json)

## Control and capability measurements

- At the as-delivered 350.0 W limit, the ten-second GEMM control delivered 1,941.06 GEMMs/s. Mean SM clock was 2190.8 MHz and power-throttle fraction was unavailable (counter delta exceeded wall time).
- All three inter-workload/final canaries and the control's internal canary returned the expected 1,024 integer answers.
- NVML responsiveness coverage was 98.56%; availability among classified intervals was 100.00%. [KV and probe observations](kv-health.json)
- At the quoted $1.09/hour, batch-8 throughput in repeats 2–8 implies $0.428 per million output tokens at continuous measured throughput. Startup and idle rental time are excluded.
- Decode-only GPU J/output token over repeats 2–8: 1.5081 at batch 1 and 0.2059 at batch 8. Each sequence contributes 511 decode intervals.
- Capability probe statuses: {'error': 227}. Volatile SRAM Correctable : 0; Remapping Failure Occurred : No.
- NVLink peer throughput is inapplicable on this single-GPU allocation. [Topology](topology.txt) · [ECC and remap diagnostics](diagnostics.txt) · [DCGM field statuses](dcgm.json)

| KV batch | Logical bytes per cached token | Prefill MiB | End MiB |
|---:|---:|---:|---:|
| 1 | 12288 | 1.500 | 2.988 |
| 8 | 12288 | 12.000 | 23.906 |

The first GEMM attempt and its retry both exceeded the throttle-counter interval bound. The throughput and clock figures above use the retry. Both raw packets retain the rejected counter values. [First attempt](gemm-attempt-1/gemm.json) · [Retry](gemm.json)

KV and responsiveness use a separate 128-output-token trial after GEMM. Raw numerical observations are preserved; host logs and physical identifiers are retained in the private acquisition archive. [Acquisition and public inventories](placement.json)
