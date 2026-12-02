# The GPU ran 61% slower. Its clock went up.

**SENTINEL field notes · December 1, 2026**

An NVIDIA L4 was completing 584 matrix multiplications per second. We added a three-millisecond sleep after each synchronized multiplication. Throughput fell to 228. Meanwhile, the mean streaming multiprocessor (SM) clock **rose from 1,465 to 2,040 MHz**, and the fraction of the interval spent power-capped fell from **99.75% to zero**. The enforced power limit stayed at 72 W. Remove the sleep and throughput returned to 584.

If an operator had seen only the job slowdown and a dashboard showing a GPU at its power ceiling, a power-limit change might have seemed reasonable. In this trial we knew what caused the slowdown because we inserted it ourselves. That gave us a question with a checkable answer: would SENTINEL accuse the power cap?

![Three aligned bar charts show L4 throughput falling during host pacing, mean SM clock rising, and power-capped time falling to zero. All three measurements recover when pacing ends.](l4-paced-phases.png)

The middle phase gives the GPU less work per wall-clock second. A clock sample describes the device at a moment in time. Throughput includes every moment the producer is asleep. A GPU can therefore clock higher while the job finishes fewer operations. The return phase matters here: it recovers to within 0.05% of baseline on the same card. SENTINEL reported a **60.93% throughput loss** and an **inconclusive power-cap diagnosis**. [Inspect the three measured intervals](../../results/l4-101.json).

## What a single point on the chart measures

The native workload reuses a 4096 × 4096 FP16 input matrix and a separate output allocation. Each iteration calls cuBLAS through its C API with FP32 accumulation, then calls `cudaDeviceSynchronize()`. The iteration counter advances after synchronization. Dividing that count by monotonic wall time gives an operator-relevant quantity: completed matrix multiplications per second, including launch, synchronization and deliberate host pacing.

A concurrent collector samples the device about twice a second. It reads the configured and enforced power limits separately, the SM clock in MHz, and NVML's cumulative power-policy counter. Each phase starts with at least 12 seconds of workload warm-up in the later runner. It requires the ten most recent configured/enforced limit pairs to agree, with a 45-second timeout. A driver-reported zero is an observation. An unsupported field is recorded with its error. [Workload implementation](../../native/workload.c) · [NVML adapter](../../native/telemetry.c) · [Experiment runner](../../experiment.py).

```mermaid
flowchart LR
    A["cuBLAS GEMM"] --> B["Synchronize + count"]
    B --> C["Completed work / elapsed time"]
    D["NVML sample"] --> E["Limits, clock, counter delta"]
    C --> F["Phase summary"]
    E --> F
    F --> G["Compare baseline, intervention, recovery"]
    G --> H["Finding + raw evidence"]
```

At a baseline power-cap time fraction of 0.9975, the fraction can rise by at most 0.0025 before reaching its physical ceiling. At 1.0 it cannot rise at all. A strict increase gate could therefore miss a real slowdown on an already power-limited GPU. A labeled intervention is needed to measure that failure mode.

The decision rule has six gates. Middle-phase throughput must drop at least 5%. The enforced limit and mean SM clock must both fall. The fraction of time power-capped must rise. The final enforced limit must equal the baseline limit, and throughput must recover to within ±5%. These thresholds are engineering choices for a controlled experiment. They have yet to be calibrated against labeled production incidents. [Exact comparisons in C](../../native/triage.c).

## The counter that claimed 19.594 seconds in 19.529 seconds

In a second L4 trial the counter advanced by 19,593,816,384 ns between the first and last baseline samples. The host measured 19.529204 seconds between those samples. The NVML field timestamps spanned 19.529201 seconds. Both clocks gave essentially the same result:

```text
19.593816384 seconds of reported capping
───────────────────────────────────────── = 1.00331
19.529204 seconds between host samples
```

Reporting this as 100% would erase the inconsistency. Treating the whole phase as lost would discard a valid count of completed GEMMs. The later paced runner preserves both pieces of information: 577.00 baseline GEMMs/s, a null usable throttle fraction, and the raw ratio. All three phases finished, so it could report a **48.71% slowdown**. Its attribution was **insufficient telemetry**. The timestamps narrow the investigation, but this packet does not establish why the counter advanced too far. [Inspect the raw nanoseconds and both timestamps](../../results/l4-301.json).

## What the 56 packets establish

The archive contains repeated measurements on a few allocations. The unit of observation is a **trial**, and repetitions on one card are correlated.

| GPU | Unchanged-limit controls | Median GEMMs/s (min–max) | Completed paced trials | Median paced loss | Insufficient telemetry | Attributed to cap |
|---|---:|---:|---:|---:|---:|---:|
| GeForce RTX 3080 Ti | 18 | 528.96 (528.87–532.99) | 11 | 52.06% | 0 | 0 |
| L4 | 4 | 577.77 (572.32–582.62) | 9 | 48.86% | 3 | 0 |

Of the 20 completed paced trials, 17 had enough telemetry to apply the rule and three abstained. None produced a power-cap attribution. Another 14 packets ended early: ten rejected a counter interval, two encountered a changing enforced limit during baseline, and two encountered a denied cap write. Those attempts stay in the archive. They measure how often the environment let us ask the question in the first place. [Trial-by-trial results](../../results/RESULTS.md) · [Acquisition method](../../results/METHOD.md).

All 56 packets passed the separate correctness canary. A CUDA kernel evaluated `x*x + 3` for 1,024 int64 inputs; the host compared each value with a C reference. A pass applies to that operation, memory allocation and execution. The GEMM throughput experiment makes no claim about the numerical correctness of every output element. [CUDA canary](../../native/canary.cu).

## The missing positive case

On the RTX 3080 Ti we requested 245 W from a 350 W configuration. On the L4 we requested 50 W from 72 W. Both containers returned **Insufficient Permissions**, and read-back verified the original settings. A different RTX 3090 trial saw its enforced limit fall from 350 W to 310 W *before SENTINEL made a write*. That natural change offers no controlled intervention. [RTX 3080 Ti packet](../../results/rtx3080ti-001.json) · [L4 packet](../../results/l4-001.json) · [RTX 3090 samples](../../results/rtx3090-baseline.json).

The next decisive run needs an exclusively assigned GPU with authorized power-limit control. Record a stable baseline, apply and read back the lower setting, measure the capped interval, restore and verify the original setting, then measure recovery. That would put a real positive example beside the negative controls and expose which gates pass or fail. Until then, sensitivity to real power-cap slowdowns remains unmeasured.

## H200 and B300 under the original power limits

On December 1, SENTINEL collected four more packets. Each device ran an unchanged-limit control and a separate intervention attempt. Each baseline timed ten seconds of 4096-square FP16 GEMMs and recorded 20 GPU samples. The four packets also contain 48 Linux component samples across their acquisition windows. All four passed the 1,024-element integer canary and offline replay.

| Device | Original → requested | Control GEMMs/s | Intervention baseline GEMMs/s | Control mean SM clock | Control power-cap time fraction |
|---|---:|---:|---:|---:|---:|
| H200 | 700 → 490 W | 5,467.71 | 5,474.19 | 1,784.25 MHz | 99.75% |
| B300 SXM6 PC | 1,100 → 770 W | 12,218.60 | 12,214.44 | 2,032 MHz | 0.00% |

![H200 and B300 SM clock samples over elapsed time in both baselines](h200-b300-sm-clock.png)

Each line starts at the first sample of its own run. The B300 clock traces overlap at 2,032 MHz. The machines ran different container images and CUDA stacks, so the throughput difference alone cannot isolate an architecture effect.

![Cumulative software power-capping time rose on H200 and remained flat on B300 in both baselines](h200-b300-cap-counter.png)

The second graph subtracts the initial cumulative counter from each reading and converts nanoseconds to seconds. On H200 the counter advanced for nearly the entire baseline. B300 recorded zero increase. The H200 thus supplies evidence that the driver reported power capping at the original limit. The counter cannot tell us how many GEMMs the device would have completed at a different setting.

Both attempts to lower the limit returned `Insufficient Permissions`. The experiment stopped after baseline and verified the original limit by read-back. Neither packet contains a capped workload phase or a recovery throughput measurement. The effect of lowering either limit therefore remains unmeasured. A repeat needs write access plus read-back of the enforced limit under load, followed by a restored workload phase. [Packets, component traces and log manifests](../../results/h200-b300-2026-12-01/README.md)

## Following a peer copy across 12 NVLinks

A topology entry tells us which path two GPUs can use. To check which path carried the workload, we rented two A100 SXM4 80 GB GPUs on Runpod. Their topology matrix showed `NV12`, and CUDA confirmed peer access in both directions. The benchmark initialized a 64 MiB source buffer, issued a peer copy, synchronized, then repeated for 12 seconds. It switched direction with a new deterministic pattern and checked the entire final destination buffer after each loop.

| Direction | Completed copies | Application bytes | Wall-clock GB/s |
|---|---:|---:|---:|
| GPU 0 → GPU 1 | 45,863 | 3,077,813,829,632 | 256.48 |
| GPU 1 → GPU 0 | 46,109 | 3,094,322,610,176 | 257.86 |

![Application bytes, sender TX and receiver RX round to 3.0778 TB forward and 3.0943 TB in reverse](a100-peer-payload.png)

The application total is the completed copy count multiplied by 67,108,864 bytes. The driver provides an independent measurement in KiB. For each of the 12 links, we subtracted the initial payload counter from the final counter, summed those differences and multiplied by 1,024. A forward copy appears once in GPU 0 TX and once in GPU 1 RX. Adding those endpoints would count the same payload twice.

![Endpoint counters minus application payload in KiB for each direction](a100-peer-differences.png)

At byte scale, forward TX was 1,024 bytes above the application total and forward RX was 1,024 bytes below. Reverse TX was 2,048 bytes above and reverse RX matched exactly. The driver reports whole KiB, and the counter snapshots bracket both loops plus setup and validation. The evidence supports agreement to within 2 KiB but cannot resolve the cause of those small differences. The rates are decimal GB/s from the timed, synchronized copy loops. Simultaneous bidirectional bandwidth remains unmeasured.

The archive includes the benchmark, four per-device payload snapshots, 88 GPU sensor records and 13 Linux component samples. To reproduce the comparison, extract the ZIP, verify its `SHA256SUMS`, and pair each row of `transfers.jsonl` with the sender and receiver logs named `before-nvlink-payload-kib.log` and `after-nvlink-payload-kib.log`. [Run report and telemetry archive](../../results/dual-a100-nvlink-2026-12-01/README.md)

## When both GPUs send at once

How much of the one-way rate can each GPU sustain while it also receives? On a second Runpod A100 SXM4 80 GB pair with the same NV12 topology, two host threads met at a barrier and issued 64 MiB peer copies on separate nonblocking CUDA streams. Each GPU had independent send and receive buffers. Each thread synchronized after every copy, as in the one-way run. The transfer loops started 3.908 microseconds apart and overlapped for 12.000176 seconds. After both threads finished, each receiver’s full 64 MiB destination buffer matched the expected pattern.

| Direction | One-way GB/s | Simultaneous GB/s | Change |
|---|---:|---:|---:|
| GPU 0 → GPU 1 | 256.48 | 251.52 | −1.94% |
| GPU 1 → GPU 0 | 257.86 | 250.46 | −2.87% |

![Each direction sustained about 250 GB/s with its peer sending concurrently](a100-duplex-throughput.png)

The simultaneous run completed 44,976 forward copies and 44,786 reverse copies. Dividing their combined payload by the interval from the first start to the last completion gives **501.98 GB/s aggregate**. The earlier one-way rates came from separate intervals on another placement. The percentages compare these two observations and include host submission and synchronization time.

![One-way sender and receiver counter differences were +1 and −1 KiB forward and +2 and 0 KiB reverse. Simultaneous differences were 0 and 0 KiB forward and −2 and +4 KiB reverse.](a100-duplex-counters.png)

For each direction, subtract the application payload from each endpoint’s counter increase summed over all 12 links. Forward TX and RX each measured exactly 2,947,547,136 KiB under simultaneous load. In reverse, the application copied 2,935,095,296 KiB. Sender TX fell 2 KiB below that total and receiver RX landed 4 KiB above it. The snapshots bracket setup and validation as well as the copy loops, and the driver exposes whole KiB. These residuals alone cannot diagnose dropped or corrupted data. [Bidirectional source, transfer timestamps and counter logs](../../results/dual-a100-duplex-2026-12-01/README.md)

## Repeating both tests on one H200 pair

The H200 trial ran both transfer modes on the same NV18 placement, with fresh counter snapshots for each mode. The earlier A100 trials used separate NV12 placements. Both used the same source, 64 MiB copies and per-copy synchronization. All four H200 destination buffers passed a full byte comparison after their transfer loops.

| Mode and direction | A100 GB/s | H200 GB/s | Change |
|---|---:|---:|---:|
| One-way, 0 → 1 | 256.48 | 357.54 | +39.4% |
| One-way, 1 → 0 | 257.86 | 360.97 | +40.0% |
| Simultaneous, 0 → 1 | 251.52 | 365.83 | +45.4% |
| Simultaneous, 1 → 0 | 250.46 | 346.16 | +38.2% |

![Per-direction application throughput for H200 and A100 in both transfer modes](h200-a100-throughput.png)

The simultaneous H200 loops overlapped for 12.000132 seconds. Dividing their combined bytes by the full shared wall-clock span gives **711.99 GB/s**, versus **501.98 GB/s** on A100. The directional rates also reveal an asymmetry hidden by that aggregate. On H200, forward throughput rose from 357.54 to 365.83 GB/s when the other GPU began sending, while reverse throughput fell from 360.97 to 346.16 GB/s. Each configuration was measured once. Placement and link count both matter when interpreting the comparison.

![Sender TX and receiver RX counter residuals in KiB, grouped by GPU, direction and concurrency](h200-a100-counters.png)

Each endpoint is compared independently with the application. Sum the after-minus-before payload counters across that GPU’s links, then subtract the loop’s copy count multiplied by 65,536 KiB. The H200 forward simultaneous loop completed 65,416 copies. Both its sender and receiver measured exactly 4,287,102,976 KiB. All four simultaneous H200 endpoint residuals were zero at the driver's KiB resolution. In the one-way windows they ranged from −1 to +1 KiB. The corresponding A100 maxima were 4 KiB simultaneous and 2 KiB one-way. Snapshots include setup and final validation, while throughput uses only the timed loops. [H200 transfer records, benchmark and counter logs](../../results/dual-h200-nvlink-2026-12-01/README.md)

## How the B300 pair compares

One B300 SXM6 PC pair ran the same CUDA and capture sources as the earlier H200 and A100 trials. Each sender copied 64 MiB, synchronized, and repeated for 12 seconds. Separate source and destination buffers allowed the two simultaneous loops to overlap for 12.000044 seconds. All four final B300 receive buffers passed a full byte comparison.

| Pair | One-way 0→1 / 1→0 (GB/s) | Simultaneous 0→1 / 1→0 (GB/s) | Simultaneous aggregate (GB/s) |
|---|---:|---:|---:|
| A100 NV12 | 256.48 / 257.86 | 251.52 / 250.46 | 501.98 |
| H200 NV18 | 357.54 / 360.97 | 365.83 / 346.16 | 711.99 |
| B300 NV18 | 652.28 / 650.54 | 661.36 / 661.33 | 1,322.70 |

![One-way and simultaneous throughput in both directions across all three GPU pairs](b300-h200-a100-throughput.png)

B300 sustained nearly equal rates in both directions under simultaneous load. Its aggregate, calculated from both loops’ completed bytes divided by their shared wall-clock span, reached 1.86× H200 and 2.63× A100. B300 and H200 each ran both modes on one 18-link placement. A100 used separate 12-link placements for the two modes. These single trials include differences in hardware, placement and software stack.

![One-way and simultaneous TX and RX counter differences from application bytes for A100, H200 and B300](b300-h200-a100-counters.png)

For each directional loop, sum the change in per-link TX at its sender and RX at its receiver, then compare each endpoint independently with the copied payload. In the B300 simultaneous forward loop, 118,262 copies accounted for 7,750,418,432 KiB. Both endpoints reported that exact increase. The reverse loop also matched exactly, as did both H200 simultaneous loops. The largest A100 simultaneous discrepancy was 4 KiB. In the B300 one-way run, each of the four endpoint counters finished 4 KiB below its application total. These whole-KiB snapshots bracket setup and verification as well as the timed copies; they do not identify the cause of that small difference. [B300 transfer records, source and link snapshots](../../results/dual-b300-nvlink-2026-12-01/README.md)

## Where the B200 pair landed

On a dual B200 Runpod placement, the simultaneous loops overlapped for 12.000058 seconds. Each GPU sent about 648 GB/s while receiving from its peer. Combined bytes divided by the common elapsed span gave **1,296.11 GB/s**, 2.0% below the B300 result. Both pairs exposed 18 bonded links.

| GPU pair | One-way 0→1 / 1→0 (GB/s) | Simultaneous 0→1 / 1→0 (GB/s) | Simultaneous aggregate (GB/s) |
|---|---:|---:|---:|
| A100 NV12 | 256.48 / 257.86 | 251.52 / 250.46 | 501.98 |
| H200 NV18 | 357.54 / 360.97 | 365.83 / 346.16 | 711.99 |
| B200 NV18 | 632.94 / 634.23 | 647.98 / 648.13 | 1,296.11 |
| B300 NV18 | 652.28 / 650.54 | 661.36 / 661.33 | 1,322.70 |

![Per-direction throughput for four GPU pairs in the separate and simultaneous copy loops](four-gpu-pairs-throughput.png)

All four comparisons used identical benchmark and capture sources: 64 MiB peer copies, synchronization after each copy, and separate source and destination buffers for concurrent traffic. All four final B200 receive buffers passed byte-for-byte verification. These were single trials. B200, B300 and H200 each used one placement for both modes; A100 used separate placements and had 12 bonded links.

![Hardware counter minus application bytes in KiB for each sender and receiver across all four GPU pairs and both modes](four-gpu-pairs-counters.png)

The B200 forward simultaneous loop issued 115,869 copies, or 7,593,590,784 KiB. Summed across the links, sender TX and receiver RX each increased by 7,593,590,783 KiB. In reverse both endpoint increases matched the copied total exactly. The one-way pattern was zero difference forward and +1 KiB at both endpoints in reverse. For comparison, the largest absolute simultaneous differences were 0 KiB on B300 and H200 and 4 KiB on A100. The counters report whole KiB, and snapshots include setup and final validation. [Transfer records, source and per-link snapshots](../../results/dual-b200-nvlink-2026-12-01/README.md)

## H100 SXM under simultaneous load

Two H100 SXM GPUs connected by 18 NVLinks each sustained essentially the same send rate with the peer sending as they did in isolation. The two copy loops overlapped for 12.000115 seconds. Their combined payload divided by the common wall-clock span yielded **739.09 GB/s**, 3.8% above the measured H200 aggregate. A subsequent energy experiment on a separate H100 placement pooled two simultaneous windows and measured **741.91 GB/s**. [Separate energy trial](../../results/dual-h100-energy-2026-12-01/README.md)

| GPU pair | One-way 0→1 / 1→0 (GB/s) | Simultaneous 0→1 / 1→0 (GB/s) | Aggregate simultaneous (GB/s) |
|---|---:|---:|---:|
| A100 NV12 | 256.48 / 257.86 | 251.52 / 250.46 | 501.98 |
| H100 SXM NV18 | 368.18 / 368.76 | 369.54 / 369.55 | 739.09 |
| H200 NV18 | 357.54 / 360.97 | 365.83 / 346.16 | 711.99 |
| B200 NV18 | 632.94 / 634.23 | 647.98 / 648.13 | 1,296.11 |
| B300 NV18 | 652.28 / 650.54 | 661.36 / 661.33 | 1,322.70 |

![Directional throughput for five Runpod GPU pairs, split by transfer mode](five-pairs-throughput.png)

Each trial used the same 64 MiB synchronized peer-copy benchmark and checked each final destination buffer byte for byte. A100 used separate placements for the two modes. Each other model used a single placement for both. Machine, link count and software stack therefore matter when comparing these single trials.

![Sender TX and receiver RX counter differences from copied bytes across five pairs and two transfer modes](five-pairs-counters.png)

The counter graph subtracts the application payload from each endpoint’s measured increase. Consider GPU 0 during the H100 simultaneous run. The C reader sums 18 paired link snapshots and reports 4,330,618,880 KiB transmitted and 4,330,749,951 KiB received. The 66,080 forward copies account exactly for TX. The 66,082 reverse copies account for 4,330,749,952 KiB, one KiB above RX. The reverse sender also matched its application total. In the one-way trial, the largest H100 difference was 2 KiB. The counter windows include setup and validation, and the source reports whole KiB. [H100 source, timings and per-link snapshots](../../results/dual-h100-nvlink-2026-12-01/README.md)

## Reproduce the finding on a CPU

From a Linux checkout with Python 3.9+, GNU Make and a C11 compiler:

```sh
make test
python3 sentinel.py explain results/l4-101.json
python3 sentinel.py explain results/l4-301.json
python3 results/audit.py
```

The first packet lets you inspect a large slowdown under a constant enforced limit. The second shows exactly which measurement prevented attribution. The audit rebuilds the phase summaries from raw samples and checks the archived answers and diagnoses. All three steps work without renting a GPU.

## Inference energy field notes

A longer inference trial measured gross energy per output token across two batch sizes on H200 and B300. The companion articles cover the hardware results and the counter replay. [What did one generated token cost?](what-did-one-token-cost.md) · [From a millijoule counter to a reproducible token measurement](replaying-a-token.md)

The native diagnostic follow-up measures 32 kernel launches per placement on A40, H200 and B300 SXM6 AC and records which reliability counters and logs the containers exposed. [Timing distributions and ECC availability](ten-microseconds.md)
