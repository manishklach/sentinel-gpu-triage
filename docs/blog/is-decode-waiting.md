# Is decode waiting on kernel launches?

On an L4, the first traced batch-one decode step of Qwen2.5-0.5B took 26.61 ms and launched 1,029 kernels. The median kernel lasted 2.14 microseconds. Recorded kernel and copy activity covered 23.29% of the step. Those numbers raise a question a utilization sample cannot answer: how much sooner could the next token arrive if the application submitted the same work as a CUDA graph? [L4 trace](../../results/l4-kernel-trace-2026-12-02/README.md)

A launch count alone cannot locate the bottleneck. CPU submission can overlap execution, and gaps in a device timeline can also reflect synchronization, dependencies or the profiler itself. NVIDIA's llama.cpp investigation found a case where the CPU had submitted work in advance and graph replay still reduced GPU-side launch overhead. A graph can reuse a submission sequence while preserving its individual kernels. [NVIDIA's llama.cpp investigation](https://developer.nvidia.com/blog/optimizing-llama-cpp-ai-inference-with-cuda-graphs)

## A paired H200 test

One Runpod H200 runs both paths in one process. Both use the same FP16 model weights, explicit attention mask, fixed-size KV cache, prompt and greedy token selection. Eager mode calls the single-step function for each token. Replay mode captures that function once, then reuses its fixed tensor addresses while the token, cache contents and position change. Prefill, graph construction and warm-up are outside the measurement window.

Each untraced window generates 128 additional tokens after prefill, at batch one. Trial order is eager, graph, graph, eager, repeated twice. CUDA events mark token completion, including the identical token-history write in each path. The first event interval in each window is omitted from the inter-token percentiles. Throughput and gross GPU energy pool elapsed host time and NVML energy deltas over 512 measured tokens per mode. This is a decode-only comparison; a service also pays for prefill, queueing and graph setup.

A separate profiler pass records a single decode step per mode. Its gap metric sums intervals with no recorded kernel between the first kernel start and last kernel end, merging overlap across streams. It excludes the leading and trailing gaps. The traces and untraced timings answer different questions: one locates gaps within an observed step, and the other measures the latency and energy a repeated workload actually experienced.

## One graph launch, almost the same device work

![Paired H200 decode throughput, gross energy, p95 latency and traced kernel gaps](h200-graph-decode.png)

| Measured quantity | Eager | Graph replay |
|---|---:|---:|
| Host kernel or graph launch calls in traced step | 1,063 | 1 |
| Device kernels in traced step | 1,063 | 1,064 |
| First-to-last kernel span | 21.054 ms | 2.845 ms |
| Summed between-kernel gaps | 18.771 ms | 0.487 ms |
| Largest between-kernel gap | 100.74 µs | 5.47 µs |
| Untraced inter-token p50 / p95 | 10.667 / 10.908 ms | 2.684 / 2.690 ms |
| Untraced pooled decode throughput | 92.93 tokens/s | 365.63 tokens/s |
| Untraced pooled gross GPU energy | 1.5034 J/token | 0.4922 J/token |

The eager trace contains 869 runtime kernel launches and 194 driver kernel launches. Replay shows one host graph launch. Comparing device kernel names and counts leaves just one extra instance, named `memcpy32_post`, in the replay trace. All eight untraced windows produced identical output token IDs. Across four windows per mode, throughput ranged from 92.57 to 93.49 tokens/s for eager and 363.28 to 366.62 tokens/s for replay.

For this workload, changing submission improved untraced decode throughput by **3.93×** and reduced gross decode energy per token by **67.3%**. The summed gaps fell by 97.4% in the two profiled steps. The eager trace's 21.05 ms kernel span alone exceeded its untraced 10.91 ms p95 inter-token latency. Instrumentation changes the timing enough that subtracting these traced gaps from a production latency budget would overstate the savings. The evidence supports graph replay on this fixed-shape, batch-one workload. Larger models, variable shapes and concurrent serving need their own measurements. [Raw traces, counters and replay command](../../results/h200-graph-decode-2026-12-02/README.md)

## Does the speedup survive at 7B?

Yes, with a smaller gain. A fresh Runpod H200 in US-NC-1 ran both models on the same physical device with the same 128-token prompt, batch size, FP16 stack and eager/static-cache implementation. Graph replay saved **7.82 ms per decoded token on 0.5B** and **5.87 ms on 7B**, using pooled elapsed time divided by emitted tokens. Each model produced identical token IDs under eager and replay across all eight windows.

![Eager versus CUDA Graph replay across Qwen model sizes on one H200](h200-graph-model-size.png)

| Measurement, eager → replay | Qwen2.5-0.5B | Qwen2.5-7B |
|---|---:|---:|
| Untraced throughput (tokens/s) | 94.83 → 367.30 | 78.75 → 146.43 |
| Untraced mean elapsed time (ms/token) | 10.55 → 2.72 | 12.70 → 6.83 |
| Untraced p95 inter-token interval (ms) | 10.57 → 2.68 | 13.00 → 6.79 |
| Gross GPU energy (J/token) | 1.4083 → 0.4633 | 3.1998 → 2.6073 |
| Device kernels in one traced step | 1,063 → 1,064 | 1,347 → 1,348 |
| Summed gaps between kernels in that step (ms) | 18.341 → 0.473 | 18.318 → 0.590 |

Both eager traces showed about 18.3 ms between kernels. Replay compressed that time to under 0.6 ms for both models. What remained inside the traced kernel spans differed: on replay, recorded kernels covered about 2.36 ms for 0.5B and 6.37 ms for 7B (span minus gaps). More device work remained per 7B step even with closely spaced launches. The untraced throughput gain was **3.87× versus 1.86×**, and gross decode energy per token fell **67.1% versus 18.5%**.

These are single-placement, batch-one measurements. The profiled gap totals exceed the untraced time saved because the traces instrument separate steps. The experiment did not measure DRAM bandwidth or isolate which operators account for the larger model's remaining kernel time. [Paired evidence and replay instructions](../../results/h200-graph-model-size-2026-12-02/README.md)

## Eight sequences on the same H200

Does a shorter gap between device kernels still matter when each step produces eight tokens? We repeated both batch sizes on one H200 in US-NC-1. With Qwen2.5-0.5B, replay raised throughput from 92.98 to 365.35 tokens/s at batch 1 (3.93×) and from 727.39 to 2,594.97 at batch 8 (3.57×). With Qwen2.5-7B the corresponding gains were 77.01 to 145.93 (1.90×) and 615.68 to 975.28 (1.58×). All four comparisons use this allocation's measurements.

![Eager and graph throughput and gross GPU energy for each model at batches 1 and 8](h200-batch-energy.png)

The distinction between throughput and a user's latency is sharpest on 0.5B. At batch 8, the replayed workload emitted one output token per 0.385 ms when averaged across all eight sequences. An individual sequence saw a p95 interval of 3.046 ms, up from 2.692 ms at batch 1. On 7B the corresponding p95 rose from 6.816 to 8.144 ms. Eight sequences shared each step, so dividing wall time by aggregate output tokens answers a different question from timing successive tokens in one sequence.

![Summed gaps in separately profiled steps alongside untraced p95 token intervals for both models and batches](h200-batch-latency.png)

For batch 8 the profiled gap total fell from 19.249 to 0.490 ms on 0.5B and from 20.734 to 0.618 ms on 7B. The device kernel counts were essentially unchanged by replay: 1,063 to 1,064 and 1,347 to 1,348 respectively, at either batch size. Much of the device work still runs after submission gaps shrink. The four untraced windows per mode show the practical difference: gross energy fell from 0.1827 to 0.0700 J/token on 0.5B and from 0.4199 to 0.3404 on 7B. Profiled gap totals include instrumentation effects and cannot be subtracted from an untraced latency measurement.

One allocation ran 0.5B before 7B and batch 8 before batch 1 for each model. The speedups describe this fixed prompt and decode shape. [Verified batch-1 bundles](../../results/h200-graph-batches-2026-12-02/batch-1/) · [Verified batch-8 bundles](../../results/h200-graph-batches-2026-12-02/batch-8/) · [Full table and protocol](../../results/h200-graph-batches-2026-12-02/README.md)

## What fills the gaps on H200?

On a fresh H200, 7B graph replay kept 52.47% of streaming multiprocessors busy at batch 8, up from 32.78% in eager mode. Its measured share of theoretical HBM bandwidth rose from 23.63% to 37.62%. The separately traced step had 0.599 ms of gaps between kernels during replay and 17.507 ms during eager execution. Each utilization bar below pools four synchronized decode windows, weighted by duration.

![Eager and graph replay SM activity, HBM bandwidth utilization and between-kernel gaps for Qwen2.5-0.5B and 7B at batches 1 and 8](h200-decode-activity.png)

The two utilization measures tell different stories. For 7B graph replay, going from batch 1 to batch 8 increased SM activity from 41.50% to 52.47% while measured bandwidth utilization fell from 41.48% to 37.62%. Both traced steps had roughly 0.60 ms of gaps. A short gap total tells us kernels followed each other closely; it cannot identify which resource limited a kernel. For the smaller model, replay also closed the gaps, yet HBM utilization stayed below 7% at both batch sizes. [Batch-1 evidence](../../results/h200-decode-activity-2026-12-02/batch-1/) · [Batch-8 evidence](../../results/h200-decode-activity-2026-12-02/batch-8/)

### From a percentage to GB/s

NVIDIA GPM reports bandwidth as a percentage of theoretical peak. For 7B batch-8 replay, multiplying 37.62% by the H200 SXM rating of 4,800 decimal GB/s gives approximately **1,806 GB/s**. The driver denied access to the direct HBM read/write byte counters. The scaled estimate therefore assumes the same peak denominator and combines both directions. [Counter definitions and device specification](../../results/h200-decode-activity-2026-12-02/README.md#what-the-counters-measure)

We checked that assumption with two runs of 8,192 copies of a 256 MiB device buffer. Counting one read and one write per copy gave about 4,204 GB/s in both runs. The GPM-scaled estimates were 3,663 and 4,174 GB/s, respectively 12.9% and 0.7% below the payload rates. Those two differences describe this copy check alone. They do not give an error bound for inference. [Raw copy observations](../../results/h200-decode-activity-2026-12-02/calibration.json)
