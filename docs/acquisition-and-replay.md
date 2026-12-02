# Acquisition and replay guide

## Reading a result

Start with the [GPU Lottery registry](registry/README.md) for comparable inference allocations and native diagnostics, or the [measurement plan](gpu-measurement-plan.md) for reliability work. Each allocation has its own evidence and scope. For Linux host traces, use the [host quick start](../README.md#first-host-trace). For per-kernel timelines use the [CUPTI L4 trace](../results/l4-kernel-trace-2026-12-02/README.md).

The inference card reports full-request GPU joules per output token, aggregate throughput, model-side TTFT and token-ready intervals. Read repeat 1 beside repeats 2–8 and all eight. The primary pilot comparison uses batch 8, repeats 2–8. Idle power is a separate 15-second loaded-model measurement. Short observed availability windows and integer canaries provide evidence about the measured interval. Failure prediction and automatic quarantine require separate validation.

## Reproducing a pilot allocation

Use a single visible device in a pinned Linux CUDA development image. Capture the assigned pod ID, data center, quoted hourly rate, image digest and benchmark revision. Check actual model, physical UUID and software versions before starting. For a two-device trial, compare private UUIDs before releasing either workload. Price the combined rental time, including setup and verification, and arm an independent deletion deadline.

Build `make gpu nvidia-diagnostics` with a matching architecture target and install Transformers 4.46.3 on the PyTorch 2.9.1 / CUDA 13.0 stack. The example below uses a fresh output and spool directory for each acquisition. Start the workstation receiver before starting the remote workload. The spool path may initially be absent.

~~~sh
# Workstation, with a configured SSH host alias and a pinned host key
python results/phase_transfer.py follow local-phases ssh pilot-host \
  "python /tmp/source/results/phase_transfer.py stream /tmp/spool"

# On the pod, from the same source revision
SENTINEL_EXPECT_GPU='NVIDIA H200' SENTINEL_NATIVE_CHECK=1 SENTINEL_SPOOL=/tmp/spool \
  bash examples/l40s_rehearsal.sh /tmp/pilot
~~~

The writer closes and atomically publishes a compressed archive for each phase. The receiver checks its SHA-256 and length before publishing it locally. Reconnecting replays the spool and checks already-recovered phases. A mismatching or truncated transfer cannot replace a verified phase. Retain the workstation phase files if the pod stops early. Only a complete inventory can become a verified card.

The acquisition order is identity and capability checks, loaded idle and inference, GEMM with intervening canaries, separate KV and responsiveness measurement, then native C diagnostics. Ring access and DCGM fields may be unavailable. A single allocation has no NVLink peer. Native diagnostics record before/after reliability, 32 timed kernel launches and the final known-answer readback.

## From checkpoint to registry

~~~sh
python results/phase_transfer.py restore local-phases private-raw
python results/export_rehearsal.py private-raw public-card placement-input.json
python results/build_rehearsal_card.py public-card
python results/verify_rehearsal_card.py public-card
python results/build_registry.py --check
~~~

The placement input uses provider fields from the live allocation, including `pod_id`, `data_center_id`, `region`, `created_at`, `gpu_type`, `hourly_usd`, image digest and source revision. For a pilot supply the same private-key-derived `gpu_alias` for visits to the same UUID. Keep that key, raw UUIDs and machine logs off the public repository. Restore verifies every file against the acquisition inventory. Export produces a separate public inventory after replacing identifiers. Independent replay checks the inference cells, canaries, GEMM, cost, KV, health coverage and native diagnostics. Confirm deletion with Runpod read-back. Publish valid cards and log incomplete allocations with reasons.

For local validation run `python -m unittest test_phase_transfer test_token_energy test_inference_performance test_gpu_health`. For existing registry data, `python results/build_registry.py --check` replays the source bundles without a GPU rental.
## Following a pilot card back to its measurements

Start with one allocation directory. The two H200s have matching layouts. [North Carolina files](../results/h200-lottery-pilot-2026-12-02/gpu-a/) · [Georgia files](../results/h200-lottery-pilot-2026-12-02/gpu-b/)

| Question | Open | Measurement boundary |
|---|---|---|
| How much GPU energy did a generated token cost? | `evidence.json` and `card.md` | Full-request GPU energy divided by generated output tokens. The decode-only row uses a shorter window starting at the first token. |
| How long did generation take? | `evidence.json` | TTFT is model-side. Inter-token intervals count each decode step once, even when that step returns eight tokens. |
| How large was the KV cache? | `kv-health.json` | Logical tensor payload in a separate 128-output-token run. GPU allocator reservations and other device allocations sit outside this measurement. |
| Did the GPU respond throughout the observation? | `kv-health.json` | Read coverage alongside availability among classified intervals. Both percentages describe the sampled window. |
| Was the native kernel correct? | `native/kernel.ndjson` | Device-event timings and a final known-answer readback for the diagnostic workload. The before/after snapshots and ring-log outcome are separate files. |

From the repo root, verify one card with `python results/verify_rehearsal_card.py results/h200-lottery-pilot-2026-12-02/gpu-a`. Change the last path component to `gpu-b` for the second card. Use `python results/build_registry.py --check` to replay both alongside the other registry entries and check the published HTML and JSON.

## Replaying the H200 model-size comparison

From the repository root, run the comparison verifier with Python. It checks both on-pod SHA-256 inventories, matches pod and device identity, software stack and prompt across models, and checks output token IDs across eager and replay within each model. The optional plotting command requires Matplotlib.

~~~sh
python results/compare_graph_models.py results/h200-graph-model-size-2026-12-02
python docs/blog/plot_graph_model_size.py
~~~

For each model and execution mode, four untraced windows contribute 512 decoded tokens. Throughput divides that token count by total elapsed time. Gross GPU J/token divides total NVML energy by the same token count. Prefill and graph capture precede the timed window. Mean ms saved per token is the difference between eager and replay in pooled elapsed ms/token. The p95 uses adjacent CUDA-event intervals.

| Metric, eager → replay | Qwen2.5-0.5B | Qwen2.5-7B |
|---|---:|---:|
| Mean elapsed ms/token | 10.55 → 2.72 | 12.70 → 6.83 |
| p95 inter-token latency (ms) | 10.57 → 2.68 | 13.00 → 6.79 |
| Summed gaps within the traced kernel span (ms) | 18.341 → 0.473 | 18.318 → 0.590 |

Each gap total comes from one separately profiled step, measured from the first kernel start to the last kernel end with overlapping execution merged. Tracing perturbs the timing. Use the untraced windows for latency savings. The earlier standalone 0.5B trial used a different rental; the paired verifier uses the fresh 0.5B and 7B bundles from the same device. [Technical blog](blog/is-decode-waiting.md#does-the-speedup-survive-at-7b) · [Paired graphs](blog/h200-graph-model-size.png) · [Standalone graphs](blog/h200-graph-decode.png) · [0.5B evidence](../results/h200-graph-model-size-2026-12-02/0.5B/) · [7B evidence](../results/h200-graph-model-size-2026-12-02/7B/)

## Replaying the H200 batch-size comparison

Run the commands below from the repository root. The comparison verifier checks all four packets against their on-pod inventories, verifies each checkpoint and checks for matching generated token IDs across modes within each configuration. It also checks that both batches and models share the device, pod, software stack and prompt. The plotting script uses Matplotlib.

~~~sh
python results/compare_graph_batches.py results/h200-graph-batches-2026-12-02
python docs/blog/plot_graph_batches.py
~~~

Each execution mode generated 512 output tokens at batch 1 and 4,096 at batch 8 across four untraced windows. For the 7B model, replay reduced elapsed time per aggregate output token from 12.986 to 6.852 ms at batch 1 and from 1.624 to 1.025 ms at batch 8. For 0.5B the corresponding pairs were 10.755 to 2.737 ms and 1.375 to 0.385 ms. Per-sequence p95 counts each inter-token interval once per batch step. The profiler contributes a separate single-step timeline per mode. [Throughput and energy figure](blog/h200-batch-energy.png) · [Gaps and latency figure](blog/h200-batch-latency.png) · [Verified packets and results](../results/h200-graph-batches-2026-12-02/README.md)

## Replaying SM and HBM activity

Run `python results/verify_decode_activity.py results/h200-decode-activity-2026-12-02` from the repository root, then `python docs/blog/plot_decode_activity.py` to generate the figure. Each model/batch folder contains token IDs, window boundaries, raw GPM values and statuses in `runs.json`, plus the eager and replay timelines. The verifier checks the inventories, shared device and within-configuration token equivalence before pooling the percentages by window duration.

Metric 2 is the percentage of SMs busy. Metric 10 is DRAM bandwidth utilization relative to theoretical peak. To replay the published GB/s estimates, multiply the unrounded metric 10 percentage by 48. The direct byte counters were permission-restricted. GPU-wide utilization samples and memory-active time have different units and are excluded from this conversion. [Figure and interpretation](blog/is-decode-waiting.md#what-fills-the-gaps-on-h200) · [Verified bundles, permission probe and copy cross-check](../results/h200-decode-activity-2026-12-02/README.md)
