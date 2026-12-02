# GPU Lottery pilot · two distinct H200 allocations

These Runpod allocations passed a private physical-UUID distinctness check before either workload started. The public aliases are keyed identifiers. The environment, prompt IDs, checkpoint revision and eight-repeat protocol matched. Each GPU generated 36,864 tokens in the primary trial. No power limits were changed.

| Measurement | H200 A · US-NC-1 | H200 B · US-GA-2 | B relative to A |
|---|---:|---:|---:|
| Gross request J/output token | 0.2083 | 0.2110 | +1.3% |
| Output tokens/s | 688.10 | 728.21 | +5.8% |
| Mean GPU watts | 143.36 | 153.64 | +7.2% |
| Mean model TTFT (ms) | 18.34 | 17.80 | -2.9% |
| Inter-token p95 (ms) | 11.74 | 11.23 | -4.3% |
| Loaded idle watts | 117.896 | 125.820 | +6.7% |
| Control GEMMs/s | 5388.424 | 5370.584 | -0.3% |
| Native kernel median (µs) | 9.600 | 9.760 | +1.7% |
| Native kernel p95 (µs) | 10.112 | 10.176 | +0.6% |

Inference rows pool batch 8, repeats 2–8. Each individual card retains repeat 1, repeats 2–8 and all eight for batches 1 and 8. Native timings are from the separate 32-launch diagnostic after inference. The control canaries and both final native readbacks passed. See the cards for ECC, log visibility, KV-cache payload, probe coverage and field errors.

- H200 A (pilot-d87e60011f48436a3b2b) ranged from 0.2061 to 0.2107 J/output token over the seven headline repeats. [Card](gpu-a/card.md) · [Placement and hashes](gpu-a/placement.json) · [Native timings](gpu-a/native/kernel.ndjson)
- H200 B (pilot-9fe3d55060c607bdb85d) ranged from 0.2086 to 0.2146 J/output token over the seven headline repeats. [Card](gpu-b/card.md) · [Placement and hashes](gpu-b/placement.json) · [Native timings](gpu-b/native/kernel.ndjson)

One visit per UUID also varies the host and placement. This pair cannot establish persistent hardware differences or decide the fleet-wide pilot gate. Both earlier budget-cutoff attempts remain in the exclusions log. [Original attempt records](attempts.json) · [Acquisition and replay guide](../../docs/acquisition-and-replay.md)

Both pod deletes returned HTTP 204 and subsequent lookups returned 404. At $5.29 per GPU-hour, 6 minutes 42 seconds each implies approximately $1.18 combined compute at the quoted rate. This estimate covers the retry only.
