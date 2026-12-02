# NVIDIA H200 · GPU Lottery pilot allocation card

US-NC-1 · NORTH_AMERICA · 2026-12-02T18:46:12.26Z · Pod `6yw211cm7th205`

Loaded-model idle **117.90 W** over a nominal 15 seconds. One allocation. The public bundle uses an allocation-scoped GPU alias.

Qwen/Qwen2.5-0.5B at `060db6499f32faf8b98477b0a26969ef7d8b9987`, float16, PyTorch 2.9.1+cu130, CUDA 13.0, Transformers 4.46.3. Each sequence used a 128-token prompt and generated 512 tokens.

## Batch 1

| Metric | Repeat 1 | Repeats 2–8 | All 8 |
|---|---:|---:|---:|
| Gross request J/output token | 5.2681 | 1.5433 | 2.0089 |
| Lowest repeat J/output token | 5.2681 | 1.5300 | 1.5300 |
| Highest repeat J/output token | 5.2681 | 1.5602 | 5.2681 |
| Output tokens/s | 23.19 | 86.30 | 64.39 |
| Mean request W | 122.16 | 133.18 | 129.36 |
| Mean model TTFT (ms) | 16.84 | 17.80 | 17.68 |
| Inter-token p50 (ms) | 42.40 | 11.53 | 11.54 |
| Inter-token p95 (ms) | 42.93 | 11.80 | 42.45 |
| Longest inter-token interval (ms) | 283.82 | 26.61 | 283.82 |

## Batch 8

| Metric | Repeat 1 | Repeats 2–8 | All 8 |
|---|---:|---:|---:|
| Gross request J/output token | 0.6487 | 0.2083 | 0.2634 |
| Lowest repeat J/output token | 0.6487 | 0.2061 | 0.2061 |
| Highest repeat J/output token | 0.6487 | 0.2107 | 0.6487 |
| Output tokens/s | 192.80 | 688.10 | 520.84 |
| Mean request W | 125.06 | 143.36 | 137.18 |
| Mean model TTFT (ms) | 18.75 | 18.34 | 18.39 |
| Inter-token p50 (ms) | 42.60 | 11.58 | 11.59 |
| Inter-token p95 (ms) | 43.42 | 11.74 | 42.64 |
| Longest inter-token interval (ms) | 48.11 | 20.59 | 48.11 |

Full-request energy includes GPU idle draw and prefill. Ratios pool totals before division. TTFT averages one model-side first-token time per request. Inter-token percentiles use nearest rank across all adjacent step intervals in the column (511 per repeat, counted once per batch step). The middle column is a prespecified repeat subset for this replay; stabilization was not tested.

Additional workload and diagnostic fields appear below.

[Acquisition packet](evidence.json) · [Placement and SHA-256](placement.json) · [Machine-readable card](card.json)

## Control and capability measurements

- At the as-delivered 700.0 W limit, the ten-second GEMM control delivered 5,388.42 GEMMs/s. Mean SM clock was 1771.6 MHz and power-throttle fraction was 0.9951.
- All three inter-workload/final canaries and the control's internal canary returned the expected 1,024 integer answers.
- NVML responsiveness coverage was 99.66%; availability among classified intervals was 100.00%. [KV and probe observations](kv-health.json)
- At the quoted $5.29/hour, batch-8 throughput in repeats 2–8 implies $2.136 per million output tokens at continuous measured throughput. Startup and idle rental time are excluded.
- Decode-only GPU J/output token over repeats 2–8: 1.5421 at batch 1 and 0.2083 at batch 8. Each sequence contributes 511 decode intervals.
- Capability probe statuses: {'error': 227}. Volatile SRAM Correctable : 0; Remapping Failure Occurred : No.
- NVLink peer throughput is inapplicable on this single-GPU allocation. [Topology](topology.txt) · [ECC and remap diagnostics](diagnostics.txt) · [DCGM field statuses](dcgm.json)

| KV batch | Logical bytes per cached token | Prefill MiB | End MiB |
|---:|---:|---:|---:|
| 1 | 12288 | 1.500 | 2.988 |
| 8 | 12288 | 12.000 | 23.906 |

KV and responsiveness use a separate 128-output-token trial after GEMM. Raw numerical observations are preserved; host logs and physical identifiers are retained in the private acquisition archive. [Acquisition and public inventories](placement.json)


The C diagnostic ran on this allocation after the frozen workloads. [Kernel timings](native/kernel.ndjson) · [Before](native/before.ndjson) · [After](native/after.ndjson) · [Kernel log outcome](native/ring.ndjson)
