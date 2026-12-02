# NVIDIA H200 · GPU Lottery pilot allocation card

US-GA-2 · NORTH_AMERICA · 2026-12-02T18:46:13.624Z · Pod `qfaa4gckf5w9qb`

Loaded-model idle **125.82 W** over a nominal 15 seconds. One allocation. The public bundle uses an allocation-scoped GPU alias.

Qwen/Qwen2.5-0.5B at `060db6499f32faf8b98477b0a26969ef7d8b9987`, float16, PyTorch 2.9.1+cu130, CUDA 13.0, Transformers 4.46.3. Each sequence used a 128-token prompt and generated 512 tokens.

## Batch 1

| Metric | Repeat 1 | Repeats 2–8 | All 8 |
|---|---:|---:|---:|
| Gross request J/output token | 5.5395 | 1.5570 | 2.0548 |
| Lowest repeat J/output token | 5.5395 | 1.5463 | 1.5463 |
| Highest repeat J/output token | 5.5395 | 1.5642 | 5.5395 |
| Output tokens/s | 23.49 | 91.28 | 67.08 |
| Mean request W | 130.10 | 142.12 | 137.83 |
| Mean model TTFT (ms) | 17.32 | 16.03 | 16.19 |
| Inter-token p50 (ms) | 41.75 | 10.88 | 10.90 |
| Inter-token p95 (ms) | 42.59 | 11.21 | 41.81 |
| Longest inter-token interval (ms) | 286.55 | 18.62 | 286.55 |

## Batch 8

| Metric | Repeat 1 | Repeats 2–8 | All 8 |
|---|---:|---:|---:|
| Gross request J/output token | 0.6797 | 0.2110 | 0.2696 |
| Lowest repeat J/output token | 0.6797 | 0.2086 | 0.2086 |
| Highest repeat J/output token | 0.6797 | 0.2146 | 0.6797 |
| Output tokens/s | 195.52 | 728.21 | 543.21 |
| Mean request W | 132.89 | 153.64 | 146.43 |
| Mean model TTFT (ms) | 16.30 | 17.80 | 17.61 |
| Inter-token p50 (ms) | 41.95 | 10.91 | 10.93 |
| Inter-token p95 (ms) | 42.46 | 11.23 | 42.00 |
| Longest inter-token interval (ms) | 68.27 | 19.54 | 68.27 |

Full-request energy includes GPU idle draw and prefill. Ratios pool totals before division. TTFT averages one model-side first-token time per request. Inter-token percentiles use nearest rank across all adjacent step intervals in the column (511 per repeat, counted once per batch step). The middle column is a prespecified repeat subset for this replay; stabilization was not tested.

Additional workload and diagnostic fields appear below.

[Acquisition packet](evidence.json) · [Placement and SHA-256](placement.json) · [Machine-readable card](card.json)

## Control and capability measurements

- At the as-delivered 700.0 W limit, the ten-second GEMM control delivered 5,370.58 GEMMs/s. Mean SM clock was 1770.0 MHz and power-throttle fraction was 0.9944.
- All three inter-workload/final canaries and the control's internal canary returned the expected 1,024 integer answers.
- NVML responsiveness coverage was 99.60%; availability among classified intervals was 100.00%. [KV and probe observations](kv-health.json)
- At the quoted $5.29/hour, batch-8 throughput in repeats 2–8 implies $2.018 per million output tokens at continuous measured throughput. Startup and idle rental time are excluded.
- Decode-only GPU J/output token over repeats 2–8: 1.5601 at batch 1 and 0.2114 at batch 8. Each sequence contributes 511 decode intervals.
- Capability probe statuses: {'error': 227}. Volatile SRAM Correctable : 0; Remapping Failure Occurred : No.
- NVLink peer throughput is inapplicable on this single-GPU allocation. [Topology](topology.txt) · [ECC and remap diagnostics](diagnostics.txt) · [DCGM field statuses](dcgm.json)

| KV batch | Logical bytes per cached token | Prefill MiB | End MiB |
|---:|---:|---:|---:|
| 1 | 12288 | 1.500 | 2.988 |
| 8 | 12288 | 12.000 | 23.906 |

KV and responsiveness use a separate 128-output-token trial after GEMM. Raw numerical observations are preserved; host logs and physical identifiers are retained in the private acquisition archive. [Acquisition and public inventories](placement.json)


The C diagnostic ran on this allocation after the frozen workloads. [Kernel timings](native/kernel.ndjson) · [Before](native/before.ndjson) · [After](native/after.ndjson) · [Kernel log outcome](native/ring.ndjson)
