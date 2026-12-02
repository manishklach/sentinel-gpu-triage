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
