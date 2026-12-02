# SENTINEL

On the same Runpod H200, CUDA Graph replay saved **7.82 ms per decoded token for Qwen2.5-0.5B** and **5.87 ms for Qwen2.5-7B**. Both models used batch-one FP16 greedy decode with a static KV cache.

| Model | Tokens/s, eager → replay | GPU J/token, eager → replay | Speedup |
|---|---:|---:|---:|
| Qwen2.5-0.5B | 94.83 → 367.30 | 1.4083 → 0.4633 | 3.87× |
| Qwen2.5-7B | 78.75 → 146.43 | 3.1998 → 2.6073 | 1.86× |

[Technical blog](docs/blog/is-decode-waiting.md#does-the-speedup-survive-at-7b) · [Comparison graphs](docs/blog/h200-graph-model-size.png) · [Verified 0.5B bundle](results/h200-graph-model-size-2026-12-02/0.5B/) · [Verified 7B bundle](results/h200-graph-model-size-2026-12-02/7B/) · [Replay guide](docs/acquisition-and-replay.md#replaying-the-h200-model-size-comparison)

A fresh H200 ran both batch sizes on the same device. CUDA Graph replay delivered 3.93× eager throughput at batch 1 and 3.57× at batch 8 for Qwen2.5-0.5B. For 7B the gains were 1.90× and 1.58×. At batch 8, replay reached 2,595 and 975 output tokens/s respectively, with per-sequence p95 intervals of 3.05 and 8.14 ms. [Technical blog](docs/blog/is-decode-waiting.md#eight-sequences-on-the-same-h200) · [Throughput and energy](docs/blog/h200-batch-energy.png) · [Launch gaps and latency](docs/blog/h200-batch-latency.png) · [Four verified bundles](results/h200-graph-batches-2026-12-02/README.md)

On a separate H200, graph replay raised Qwen2.5-7B batch-8 SM activity from 32.78% to 52.47% and measured DRAM bandwidth utilization from 23.63% to 37.62%. Replay left 0.599 ms of between-kernel gaps in the traced step, down from 17.507 ms. The 37.62% HBM reading scales to an estimated 1,806 GB/s using the published peak. [Graphs for both models and batches](docs/blog/h200-decode-activity.png) · [Technical blog](docs/blog/is-decode-waiting.md#what-fills-the-gaps-on-h200) · [Verified bundles and copy cross-check](results/h200-decode-activity-2026-12-02/README.md)

[GPU Lottery registry](docs/registry/README.md) · Sortable allocation cards, raw measurements, exclusions and downloadable JSON.

Two distinct H200s ran the same frozen protocol. At batch 8 over repeats 2–8, US-NC-1 delivered 688.10 tokens/s at 0.2083 J/token and US-GA-2 delivered 728.21 tokens/s at 0.2110 J/token. Both native known-answer checks passed. [Technical blog and graphs](docs/blog/two-h200s.md) · [Comparison and evidence](results/h200-lottery-pilot-2026-12-02/comparison.md)

SENTINEL records what a Linux system does while a workload runs. Use it to investigate CPU contention, memory pressure, disk and network activity, or an NVIDIA GPU slowdown. The host collector records timestamped component counters and hardware attributes. The GPU runner adds a correctness check, controlled workload phases and an auditable diagnosis. Longitudinal degradation detection and workload recovery after faults are goals for future validation.

[H200 and B300 trial results](results/h200-b300-2026-12-01/README.md) include loaded GPU baselines, correctness checks, Linux telemetry and the outcome of both power-cap attempts.

To inspect a pilot result locally, run `python results/build_registry.py --check` from the repository root. Each H200 card includes batch 1 and batch 8, first-token and inter-token latency, gross and decode-only GPU energy, and a separate KV-cache trial. Both H200s reached 23.906 MiB of logical cache payload at batch 8 in that trial. [Guide to card fields and source files](docs/acquisition-and-replay.md#following-a-pilot-card-back-to-its-measurements)

[Acquisition and replay guide](docs/acquisition-and-replay.md) · Frozen protocol, checkpoint recovery, evidence verification and publication.

## Choose a workflow

| Operator question | Entry point | Evidence to open first |
|---|---|---|
| What changed while my command ran? | `host.py --output run -- COMMAND [ARGS...]` | `run/manifest.json` for workload timing and exit status, then `components.jsonl` |
| Is an already-running service under resource pressure? | `host.py --seconds 60 --output window` | Pressure, paging, scheduler and device counters across the window |
| Is an EC2 guest reaching an ENA allowance? | `ec2.py --seconds 60 --output guest` | Per-interface ENA counters when the driver and ethtool expose them |
| Does a lower GPU limit explain a slowdown? | `experiment.py` on an exclusively assigned NVIDIA GPU | Phase throughput, enforced limits, throttle fractions and restoration status |
| Can I reproduce a published finding locally? | `make test`, then `python3 results/audit.py` | Recomputed GPU summaries, answers and diagnoses |

## First host trace

From a Linux checkout with Python 3.9+, Make, a C11 compiler and matching Python development headers:

~~~sh
make host
python3 host.py --interval 1 --sysfs-interval 3 --label mixed-load \
  --output first-trace -- python3 examples/mixed_load.py
python3 -m json.tool first-trace/manifest.json
~~~

Choose a fresh output directory for each run. The example exercises CPU, resident memory, synchronized writes and TCP loopback for about six seconds. Replace the command after `--` with your own application. Treat the trace as namespace-visible system activity: other jobs, kernel work and the hypervisor can affect it.

### Reading the two time series

| File | Contents | Interpretation |
|---|---|---|
| `manifest.json` | Requested interval, label, timestamps, sample count and completion status; child exit code in command mode | A completed capture can contain a failed workload. Check both statuses. |
| `components.jsonl` | One JSON object per fast sample, including stage, timestamps, collection duration and component backend | Difference cumulative counters between adjacent samples and divide by actual elapsed time for rates. Read gauges such as available memory directly. |
| `sysfs.jsonl` | Before/after snapshots plus periodic readings of visible CPU policies, sensors, PCIe, NUMA and block queues | Inspect the field inventory for that host. A family marked `no visible fields` has unknown values. |

Fast and sysfs intervals default to 2 and 15 seconds respectively. For CPU utilization, difference per-mode ticks and avoid counting guest ticks twice. For disk bytes, multiply the read/write sector deltas by 512. For network activity, compare each interface separately; traffic on loopback can dominate a local benchmark. A decreasing counter needs a new measurement interval. [Metric catalog and source manuals](docs/component-metrics.md)

Each new experiment writes a sibling `<packet>.machine-logs/` directory. Export **both** the JSON packet and this directory before terminating a rental. The manifests distinguish captured, empty and unavailable sources. The sidecar can contain host identifiers and process details and is excluded from Git by default. See the [measurement plan](SPEC.md#reliability-degradation-and-fault-tolerance) for the H200 and B300 trial design.

## Hardware validation checkpoint — December 1, 2026

**Field notes:** [The GPU ran 61% slower. Its clock went up.](docs/blog/when-a-gpu-slows-down.md) A measured L4 slowdown, two timing clocks, and the evidence behind SENTINEL's first 56 hardware packets.

The first campaign collected 56 live packets from RTX 3090, RTX 3080 Ti and L4 runs. All 56 passed the 1,024-element integer check and the offline evidence audit. An earlier RTX 3070 smoke test also passed and is documented separately. [Results](results/RESULTS.md) · [Trial method](results/METHOD.md)

Twenty completed software-paced trials tested whether a deliberately slowed workload would trigger a power-cap diagnosis. Zero triggered one. Three L4 trials had insufficient counter telemetry for attribution. Eighteen unchanged-limit controls on the RTX 3080 Ti had a median throughput of 528.96 GEMMs/s. Four on the L4 had a median of 577.77 GEMMs/s.

### H200 and B300 under load

The H200 control sustained **5,467.71 GEMMs/s at a 700 W enforced limit**. The B300 SXM6 PC control sustained **12,218.60 GEMMs/s at 1,100 W**. Both used a ten-second 4096-square FP16 GEMM phase. All four new packets passed the integer canary and offline replay, bringing the two campaigns to 60 audited packets.

![Measured increase in the software power-capping counter on H200 and B300](docs/blog/h200-b300-cap-counter.png)

The H200 counter advanced throughout most of its baseline. Both drivers denied the requested lower limits (490 W and 770 W), and read-back verified the originals. Without throughput under the lower limit, SENTINEL could not measure the slowdown caused by that change. The archives include 48 Linux component samples plus GPU diagnostics, topology, NVLink output and collection-status manifests. [Clock traces and interpretation](docs/blog/when-a-gpu-slows-down.md#h200-and-b300-under-the-original-power-limits) · [Download the evidence](results/h200-b300-2026-12-01/README.md)

**Resume point.** Positive power-cap attribution on hardware is still open. The RTX 3090 trials encountered changing enforced limits during baseline. The RTX 3080 Ti and L4 containers denied the cap write and verified the original limit. Resume on an exclusively assigned GPU whose operator permits changing the power limit. Capture one baseline, capped and restored packet, verify the original setting, then replay the diagnosis against the raw evidence.

### Dual A100 peer transfers over NVLink

Two Runpod A100 SXM4 80 GB GPUs sustained **256.48 GB/s** from GPU 0 to GPU 1 and **257.86 GB/s** in reverse. Each direction ran alone for 12 seconds with 64 MiB peer copies. Across 12 bonded links, sender TX and receiver RX each agreed with the application’s copied payload to within **2 KiB** over more than 3 TB per direction.

![Sender TX and receiver RX differ from copied payload by +1 and −1 KiB forward, +2 and 0 KiB in reverse](docs/blog/a100-peer-differences.png)

[Counter reconciliation in the technical blog](docs/blog/when-a-gpu-slows-down.md#following-a-peer-copy-across-12-nvlinks) · [Benchmark source, measurements and telemetry archive](results/dual-a100-nvlink-2026-12-01/README.md)

With both directions active together, the A100 pair delivered **501.98 GB/s aggregate** over a 12.00024-second shared window. GPU 0 → 1 sustained 251.52 GB/s and GPU 1 → 0 sustained 250.46 GB/s. Sender TX and receiver RX totals agreed with the application's copied bytes to within 4 KiB in both directions.

![One-way versus simultaneous throughput by direction](docs/blog/a100-duplex-throughput.png)

[Throughput and TX/RX comparison](docs/blog/when-a-gpu-slows-down.md#when-both-gpus-send-at-once) · [Bidirectional benchmark and telemetry](results/dual-a100-duplex-2026-12-01/README.md)

### Dual H200 and A100 NVLink comparison

One H200 pair ran both the one-way and simultaneous tests. With both GPUs sending, it sustained **711.99 GB/s aggregate**, 41.8% above the A100 pair’s 501.98 GB/s. During simultaneous transfers, H200 sender TX and receiver RX each matched the application payload exactly at KiB resolution in both directions. The H200 pair had 18 bonded links and the A100 pairs had 12.

![H200 and A100 throughput in each direction for one-way and simultaneous transfers](docs/blog/h200-a100-throughput.png)

[Throughput and endpoint counter graphs](docs/blog/when-a-gpu-slows-down.md#repeating-both-tests-on-one-h200-pair) · [H200 benchmark, raw counter snapshots and transfer records](results/dual-h200-nvlink-2026-12-01/README.md)

### Dual B300, H200 and A100 NVLink comparison

Two B300 SXM6 PC GPUs sustained **1,322.70 GB/s aggregate** while sending and receiving simultaneously, versus **711.99 GB/s** on H200 and **501.98 GB/s** on A100. B300 delivered 652.28 and 650.54 GB/s in the separate one-way loops. During simultaneous copies, both endpoints in both directions matched the application payload exactly at the counters’ KiB resolution.

![Measured one-way and simultaneous throughput on B300, H200 and A100 GPU pairs](docs/blog/b300-h200-a100-throughput.png)

[Three-way throughput and TX/RX counter graphs](docs/blog/when-a-gpu-slows-down.md#how-the-b300-pair-compares) · [B300 trial report and telemetry](results/dual-b300-nvlink-2026-12-01/README.md)

### Dual B200 and the four-way NVLink comparison

The B200 pair sustained **1,296.11 GB/s aggregate** with both GPUs sending, 2.0% below the B300 pair’s 1,322.70 GB/s. H200 reached 711.99 GB/s and A100 reached 501.98 GB/s. Across both B200 transfer modes, sender TX and receiver RX agreed with each other in every direction and stayed within 1 KiB of the application payload.

![One-way and simultaneous throughput per direction on A100, H200, B200 and B300](docs/blog/four-gpu-pairs-throughput.png)

[Four-way throughput and TX/RX counter graphs](docs/blog/when-a-gpu-slows-down.md#where-the-b200-pair-landed) · [B200 trial report and telemetry](results/dual-b200-nvlink-2026-12-01/README.md)

### Dual H100 SXM and the five-pair NVLink comparison

The H100 SXM pair sustained **739.09 GB/s aggregate**, with each GPU sending about 369.55 GB/s while receiving from its peer. The one-way rates were 368.18 and 368.76 GB/s. All four final 64 MiB receive buffers passed byte comparison.

![One-way and simultaneous throughput on A100, H100 SXM, H200, B200 and B300 pairs](docs/blog/five-pairs-throughput.png)

To reproduce a GPU’s TX/RX totals on Linux, extract the H100 public ZIP to `/tmp/h100` and run the following from the repository root. The C11 reader compares snapshots for the same device and returns the link count and cumulative TX/RX increases in KiB.

~~~sh
make build/nvlink-delta
build/nvlink-delta /tmp/h100/duplex/0/before-nvlink-payload-kib.log /tmp/h100/duplex/0/after-nvlink-payload-kib.log
~~~

[Five-pair graphs and interpretation](docs/blog/when-a-gpu-slows-down.md#h100-sxm-under-simultaneous-load) · [H100 SXM trial report and telemetry](results/dual-h100-nvlink-2026-12-01/README.md)

### GPU energy per transferred GB

A native C peer-copy workload records the total-energy counter on both GPUs at each phase boundary. Two passes on dual A100 SXM4 GPUs measured 0.781–0.785 gross J/GB with simultaneous traffic. [Per-device energy, power cross-check and benchmark](results/dual-a100-energy-2026-12-01/README.md)

A separate H100 SXM energy trial measured 0.649 gross J/GB at 741.91 GB/s pooled across two simultaneous phases. The earlier 739.09 GB/s figure comes from a single simultaneous window in the NVLink trial. The energy trial’s pooled one-way result was 1.044 J/GB. [H100 and A100 energy comparison](results/dual-h100-energy-2026-12-01/README.md)

### GPU energy per generated token

The matched-stack follow-up ran eight repeats per batch on H200 and B300 SXM6 AC using PyTorch 2.9.1 and CUDA 13.0. At batch 8 the pooled full-request figures were 0.2520 and 0.2925 J/token respectively. The first H200 repeat at both batch sizes was substantially slower. [Repeat ranges, idle watts, latency and raw evidence](results/matched-token-energy-2026-12-02/README.md)

At batch 8, H200 delivered 694 output tokens/s at 0.211 J/token and B300 SXM6 AC delivered 779 at 0.332 J/token on Qwen2.5-0.5B FP16. Each figure pools four full requests on one placement. H200 ran PyTorch 2.4.1 / CUDA 12.4 and B300 SXM6 AC ran PyTorch 2.9.1 / CUDA 13.0. The GEMM and NVLink trials used B300 SXM6 PC. At batch 1 the AC placement drew 231.43 W at loaded idle and 244.40 W during inference. Its four full requests ranged from 2.4875 to 2.8440 J/token. [Read the illustrated comparison](docs/blog/what-did-one-token-cost.md) · [Replay the counter measurements](docs/blog/replaying-a-token.md)

A single A100 SXM measured 1.712 gross J/output token at batch 1 and 0.232 at batch 8 on Qwen2.5-0.5B FP16. [Inference measurements, power and token-count definitions](results/a100-token-energy-2026-12-02/README.md)

The longer Runpod protocol collects four repetitions per batch size at 512 output tokens per sequence. [Measurements and raw evidence](results/h200-b300-token-energy-2026-12-02/README.md)

To repeat an inference-energy trial, use a Linux CUDA environment with PyTorch, Transformers and a single NVML-visible GPU. The archived trials use Transformers 4.46.3, a pinned checkpoint, FP16, a fixed prompt, greedy cached decoding and GPU synchronization at the measurement boundaries.

~~~sh
python3 token_energy.py --prompt-tokens 128 --output-tokens 512 --batches 1 8 --repeats 4 --idle-seconds 10 --output evidence.json
python3 results/summarize_token_energy.py evidence.json
~~~

For a different compatible causal language model, pass both `--model` and its 40-character `--revision`. The runner warms each batch size, alternates the batch order each repeat, and retains timestamps, millijoule readings, environment versions and token IDs. The offline report computes watts, throughput, and gross joules per output token from pooled totals. Request includes prefill and every output token. Decode excludes the first token. Short prefill windows may be below the NVML counter update interval; use longer windows for energy comparisons. Wattage covers the single GPU during model execution, including idle draw. The benchmark excludes tokenization, loading and host energy.

## Implementation

### Monitor a Linux workload

The [loaded Sydney Graviton trial](results/host/sydney-graviton-2026-12-01/README.md) includes both raw streams, per-workload receipts, ENA counters and a component visibility inventory from the ARM64 C build.

Run `make host` on the target Linux machine to build the C collection backend. It requires a C11 compiler and the development headers for the Python interpreter running SENTINEL (`python3-dev` on Ubuntu, `python3-devel` on Amazon Linux). Host, EC2 and GPU runs automatically use it for per-core CPU counters, network interfaces, block I/O, memory and VM counters, and sysfs sensor discovery and reads. Python retains CLI and workload orchestration, JSON serialization, ancillary procfs sources and the source-only fallback for minimal guests. Build outside the timed interval. To verify the backend, run `python3 -c "from components import _linux_metrics; print(_linux_metrics.__file__)"` from this checkout.

Use the shared collector on bare metal, VMs or containers. It needs Python 3.9+ and runs independently of CUDA and cloud credentials. Choose a time window for an existing service, or bracket a real command with before, during and after samples. The command form propagates the workload exit code.

~~~sh
python3 host.py --seconds 60 --output service-window
python3 host.py --interval 1 --sysfs-interval 3 --label mixed-load --output load-trace -- python3 examples/mixed_load.py
~~~

The mixed workload hashes 32 MiB of resident memory, synchronizes temporary-file writes and transfers data over TCP loopback. Substitute your application to measure production-like behavior. The Sydney idle run was a deployment smoke test.

### EC2 CPU-only collection

On an existing Linux EC2 instance, run the following from the checkout with Python 3.9+. No GPU, CUDA build, AWS CLI or IAM role is required for guest sampling.

~~~sh
python3 ec2.py --seconds 60 --interval 2 --identity --output ec2-run-001
~~~

Use a new output directory on the filesystem whose capacity you want measured. The JSONL trace includes per-core CPU ticks, memory and paging, pressure stalls, block-device I/O, filesystem capacity, network-interface counters, and visible cgroup limits. On instances using the ENA driver, install `ethtool` to capture exposed bandwidth, PPS and connection-tracking allowance counters. NVMe model and serial fields in the manifest help correlate Linux devices with EBS volumes on Nitro. Keep the trace private if it includes infrastructure identifiers.

The optional `--identity` flag obtains instance ID, type, region and Availability Zone from IMDSv2. Guest sampling continues when metadata is disabled. Measurements come from the running Linux guest; CloudWatch service metrics such as EBS burst balance have a different source and cadence. [AWS instance metrics](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/viewing_metrics_with_cloudwatch.html) · [ENA counters](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/monitoring-network-performance-ena.html) · [EBS metrics](https://docs.aws.amazon.com/ebs/latest/userguide/using_cloudwatch_ebs.html)

The [component metric catalog](docs/component-metrics.md) describes the CPU, memory, disk, network, container and hardware-sensor evidence collected alongside GPU measurements. Raw host telemetry stays with the local machine-log bundle.

The C libraries in [native](native/) query NVML, change power limits, validate telemetry intervals, calculate phase summaries, apply the diagnostic rule, and drive cuBLAS through its C API. A CUDA C kernel calculates the known answers on the device. Python handles argument parsing, phase scheduling, restoration, and JSON persistence through standard-library ctypes bindings.

## Build and try the CPU replay

On Linux or Ubuntu under WSL, install a C11 compiler, GNU Make and Python 3.9 or newer. From the repository root:

~~~sh
make test
python3 sentinel.py report examples/power-cap.json
~~~

The example is synthetic. It yields 24% throughput loss at the lower limit and recovery to 99% of baseline. The replay and unit tests run on CPU. GPU code builds separately.

## Run on a GPU

Use an idle, exclusively assigned physical NVIDIA GPU on Linux. Use a CUDA development image with nvcc, cuBLAS, NVML headers, a compatible host driver, and permission to change the GPU power limit. The build defaults to /usr/local/cuda. Set CUDA_HOME for another toolkit prefix and CUDA_FLAGS if your GPU requires a specific nvcc architecture target. Some rented containers provide read-only access.

~~~sh
make gpu
nvidia-smi --query-gpu=index,uuid,power.min_limit,power.limit --format=csv
python3 sentinel.py probe --device 0
python3 sentinel.py canary --device 0
~~~

The standalone canary uses a CUDA-visible index. The experiment accepts an nvidia-smi index or full GPU UUID and binds CUDA to that UUID. Run one experiment at a time on the assigned GPU. The following example uses 50 W. Choose a value in the reported range and below the current limit for your device.

~~~sh
python3 experiment.py --device 0 --cap-watts 50 --seconds 20 --output incident-001.json
~~~

The output path must be new. Keep it on persistent storage or export it before releasing the pod. A complete run exits zero even if the diagnosis is inconclusive. An incomplete experiment exits nonzero and records the error and available evidence. A standalone canary exits nonzero for a mismatch or an unavailable test. Replay a completed packet with `python3 sentinel.py report incident-001.json`.

### GPU and NVLink telemetry on Runpod

Each phase sample includes a `gpu_sensors` object with board power draw (W), GPU temperature (°C), memory clock (MHz) and PCIe transmit/receive throughput (NVML KB/s). Each field records its own availability. These optional readings sit alongside the existing SM clock, power-limit and throttling measurements.

Before and after each experiment, the selected GPU is queried for NVLink state, peer mapping, link data rate, payload and wire traffic (TX/RX KiB), aggregate errors and per-lane errors where supported. Look in the machine-log manifests for command arguments, timestamps, status and checksums. For a traffic rate, subtract successive counters for the same link and direction and divide by elapsed seconds. Discard intervals with a reset or a missing reading. The link data-rate query describes capacity. A single-GPU GEMM can leave peer links idle. Driver output can report unsupported fields even when a log was captured. [NVIDIA NVLink command reference](https://docs.nvidia.com/deploy/nvidia-smi/#nvlink)

## Read the incident

Run `python3 sentinel.py explain results/rtx3080ti-001.json` for a short operator view with measured phase throughput, clock, limit, correctness outcome and restoration status. The original JSON contains every recorded sample.

For a read-only workload control, run `python3 experiment.py --device 0 --control --seconds 30 --output control-001.json`. This captures the integer check and one warmed throughput interval without writing a power limit. Compare repeated controls on the same device to estimate natural variability.

Start with `status`, `error`, and `restoration`, then inspect `canary.status` and `diagnosis`. Compare each phase's throughput, enforced limit, mean clock and throttled fraction. If recovery fails, investigate workload variability or other constraints before attributing the slowdown. A correctness mismatch warrants an independent retest and preservation of both answer arrays.

If a run is forcibly killed while restoration is pending, compare the current limit against `original_limit_w` and restore it on the recorded GPU UUID using `nvidia-smi -i GPU-... -pl ORIGINAL_WATTS`. A denied cap write, unavailable counter, or driver error produces an incomplete experiment. Keep the packet for debugging.

The [v1 specification](SPEC.md) defines the measurement model, provisional thresholds, acceptance tests, and remaining hardware validation.

[Live GPU trial results](results/RESULTS.md)

Use `--pace-ms 2` in place of `--control` to apply a two-millisecond host delay in the middle of a three-phase run. This negative control exercises attribution on hosts with read-only power settings.

After building the C core with `make`, run `python3 results/audit.py` to recompute archived phase summaries, correctness checks, and completed diagnoses from the public packets.

## License

SENTINEL is distributed under the [MIT License](LICENSE).

### CUDA kernel traces

The optional C CUPTI collector records per-launch timing and resources during prefill and decode. In one traced run per batch on a single L4, the first decode step issued 1,029 kernels at batch 1 and 1,053 at batch 8. [Timeline, control comparison, raw activity and replay instructions](results/l4-kernel-trace-2026-12-02/README.md)

### Inference latency, utilization and bandwidth

Use a Linux single-GPU environment, build the C NVML adapter, then enable the performance packet. Replay also accepts older token-energy packets.

~~~sh
make build/libtriage_nvml.so
python token_energy.py --performance --sample-ms 200 --output-tokens 512 --repeats 4 --output performance.json
python results/inference_performance.py performance.json
~~~

Aggregate output tokens/s includes all sequences and prefill. Model TTFT measures synchronized request start through first token selection, excluding queuing, tokenization and network delivery. Mean decode step time divides wall time after the first token by subsequent steps per sequence. Optional CUDA events record adjacent token-ready intervals on the inference stream, one interval per batch step. The report retains sample count and nearest-rank p50/p95. Event placement and the existing first-token synchronization can affect timings.

The native NVML sampler records device GPU-active time (%), memory read/write active time (%), VRAM used/total (%), and PCIe TX and RX throughput in NVML KB/s. Each rate represents its device-defined sampling window. The replay summarizes polls contained within a request. Short requests may contain no polls, and overlapping hardware windows can repeat a reading. Raw samples retain errors independently of numeric zero. HBM read/write GB/s requires separate DRAM hardware counters. Existing NVLink peer-copy bandwidth results cover inter-GPU transfers.

| Archived longer trial | Batch | Output tokens/s | Mean model TTFT (ms) | Mean decode step (ms) |
|---|---:|---:|---:|---:|
| H200 | 1 | 95.04 | 15.80 | 10.51 |
| H200 | 8 | 694.15 | 16.30 | 11.52 |
| B300 SXM6 AC | 1 | 94.02 | 14.88 | 10.63 |
| B300 SXM6 AC | 8 | 779.06 | 14.86 | 10.26 |

These four-repeat archives contain the synchronized start, first-token and end boundaries. Per-token tail latency and utilization samples require a new instrumented run.

Two repeats per batch on one A40 placement validated per-token events, all five NVML fields, and provider-reported location. Runpod assigned CA-MTL-1 in NORTH_AMERICA. [A40 latency, utilization, PCIe bandwidth and placement](results/a40-inference-performance-2026-12-02/README.md)

### KV cache and observed GPU availability

Pass `--kv-cache --performance` to the single-GPU inference benchmark to capture per-layer KV tensor payloads and UUID-scoped health probes alongside tokens/s and model TTFT. Build the C NVML adapter with `make build/libtriage_nvml.so` first. Replay the raw packet with `python results/cache_health.py evidence.json`. The collector supports standard key/value tensors shaped [batch, heads, positions, head dimension]. The replay currently validates FP16. [L40S measurements, accounting method and observation coverage](results/l40s-kv-health-2026-12-02/README.md)

### L40S allocation dress rehearsal

One live L40S placement completed the matched-stack inference protocol, a read-only GEMM control with one retry, integer canaries and separate KV-cache and device-responsiveness measurements. The counter bound rejected both throttle fractions; all 227 DCGM queries encountered host-engine connection errors. The independently replayed card keeps both limitations alongside the measured results. [Allocation card and numerical evidence](results/l40s-dress-rehearsal-2026-12-02/card.md)

### Native NVIDIA kernel and reliability diagnostics

On a Linux NVIDIA host, build with `make nvidia-diagnostics` using CUDA Driver and NVML development headers and link libraries. The three C tools emit newline-delimited JSON. The kernel-log tool can also be built alone with `make build/nvidia-kernel-log` on Linux without CUDA.

~~~sh
build/nvidia-snapshot > before.ndjson
build/nvidia-kernel-check > kernel-check.ndjson
build/nvidia-snapshot > after.ndjson
build/nvidia-kernel-log > visible-kernel-events.ndjson
~~~

- **Kernel performance and correctness.** The active check visits each CUDA-visible device, JIT-compiles a portable PTX integer-store kernel, warms it once and records 32 CUDA-event timings in milliseconds. Each launch writes 4 MiB of logical payload. The final launch verifies all 1,048,576 output words against a CPU reference. Use the PCI bus ID to correlate a physical device with the NVML snapshot. The timings describe this diagnostic kernel; the CUPTI collector remains the path for tracing application kernels. Cache residency affects throughput derived from the logical byte count.
- **GPU reliability.** The passive snapshot enumerates NVML-visible physical devices independently of CUDA ordinals. It records UUID, PCI bus ID, volatile and aggregate corrected/uncorrected ECC, PCIe replay count, remapped rows and pending/failure flags. Each failed query retains its vendor status and numeric code. Compare snapshots for the same UUID and counter lifetime; decreases can indicate resets. When the binary is built, the existing experiment runner automatically archives its before/after snapshots in the hashed machine-log bundle.
- **Linux kernel messages.** The C log reader snapshots up to 4 MiB of the visible kernel ring and retains NVIDIA driver, Xid/SXid, NVLink/NVSwitch and PCIe/AER lines. Messages retain their original text, including any device address and timestamp supplied by the source. The scope is host-wide and can include earlier boots' imported log lines when filtering saved input. Use `build/nvidia-kernel-log --stdin < saved-kernel.log` for offline filtering. Read errors and zero matching lines have distinct output records.
- **Coverage.** Discovery is capability-based. Driver support, container visibility, MIG, permissions and device generation determine the available fields and JIT support. A per-device check failure is recorded and scanning continues. Missing driver libraries must be installed for the corresponding executable to load. A successful pattern check covers one workload and memory allocation.

The [live A40 validation](results/native-a40-2026-12-02/README.md) includes all 32 CUDA-event durations, both reliability snapshots, the kernel-ring permission result and a replayable inventory.

[H200 and B300 SXM6 AC native diagnostics](results/native-h200-b300-2026-12-02/README.md) add matched kernel timings and readable ECC totals on one placement per GPU.

### A 4 MiB kernel on three rented GPUs

Over 32 launches per allocation, median GPU-event time was 10.368 µs on A40, 9.824 µs on H200 and 9.696 µs on B300 SXM6 AC. All three final readbacks passed. Both H200 and B300 exposed four ECC totals with zero readings; the A40 returned unsupported. All three containers denied kernel-ring access. [Technical field note and counter availability graph](docs/blog/ten-microseconds.md) · [GPU Lottery registry](docs/registry/README.md)

![All native kernel timings for the A40, H200 and B300 SXM6 AC allocations](docs/blog/native-kernel-times.png)
