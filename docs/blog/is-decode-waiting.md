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
