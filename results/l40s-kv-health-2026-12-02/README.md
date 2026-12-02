# KV cache and observed GPU availability on L40S

One Runpod L40S in US-MO-1 ran the pinned FP16 Qwen2.5-0.5B checkpoint with 128 prompt and 128 generated tokens per sequence, two repeats per batch. The collector retained key and value tensor shape, dtype and logical bytes for each of 24 layers after prefill and after decode.

| Batch | Cache after prefill | Cache after decode | Aggregate tokens/s | Mean model TTFT |
|---|---:|---:|---:|---:|
| 1 | 1.500 MiB | 2.988 MiB | 89.87 | 19.73 ms |
| 8 | 12.000 MiB | 23.906 MiB | 723.64 | 19.56 ms |

Each cached position cost 12 KiB per sequence across all layers. The final cache contains 255 positions because the final generated token has been selected and has yet to enter a forward pass. These are logical tensor bytes. Allocator reservations, fragmentation, and serving-engine evictions require other measurements. The prefill snapshot runs after the first-token boundary and adds instrumentation to the subsequent timing window.

The UUID-scoped NVML temperature probe succeeded 24 times. Under the interval rule below, 5.598 s were classified healthy, 0 s failed and 0.112 s unobserved. Coverage was 98.05%, with 100% availability among classified intervals. This short run establishes device responsiveness during the benchmark. It supplies no lifetime, reset history or fleet uptime estimate.

The probe uses the host monotonic clock. Two consecutive successful probes for the same UUID classify the intervening interval as healthy if separated by at most twice the requested period. Two consecutive device-lost errors use the same rule for failed time. Transitions, other errors, larger gaps and the two edges remain unobserved. Raw records preserve the vendor error text.

Replay with `python results/cache_health.py results/l40s-kv-health-2026-12-02/evidence.json`. The replay checks each FP16 tensor payload, position count and batch total, then derives health coverage and latency from raw observations. [Raw evidence](evidence.json) · [Summary](summary.json) · [Provider placement and acquisition SHA-256](placement.json)
