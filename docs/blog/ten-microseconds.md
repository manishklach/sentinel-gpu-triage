# What ten microseconds can tell us about a rented GPU

The H200 and B300 SXM6 AC placements finished the same diagnostic kernel within 0.128 µs of each other at the median. Their order reversed at p95. The clearest difference across the three rentals appeared elsewhere: H200 and B300 let us read four ECC counters, while the A40 returned an explicit unsupported status for every one.

![All 32 GPU-event timings per placement, with median and nearest-rank p95 marked](native-kernel-times.png)

## What happened inside the timed interval?

A C program passed PTX to the CUDA driver for compilation on each device. After one warm-up, each of 32 launches wrote a deterministic integer pattern across 1,048,576 words (4 MiB). CUDA events measured the GPU interval around each launch. After the final launch, the collector copied the buffer back and compared every word against a CPU reference. All three readbacks matched. The check covers one allocation and one pattern per placement; its timings include cache effects.

| Placement | Median µs | p95 µs | Min–max µs |
|---|---:|---:|---:|
| A40 · CA-MTL-1 | 10.368 | 11.520 | 9.728–11.744 |
| H200 · US-NC-1 | 9.824 | 10.400 | 9.632–10.816 |
| B300 SXM6 AC · US-WA-2 | 9.696 | 11.104 | 8.832–12.128 |

The horizontal position of each dot shows its event duration. Vertical offsets separate nearby points. With 32 launches, nearest-rank p95 is the 31st sorted observation, so one or two launches can move it appreciably. Each row comes from one rental. These intervals characterize the diagnostic workload on those placements.

## Which errors could we actually observe?

![Availability matrix for four ECC counters and Linux kernel-ring access on all three placements](native-counter-visibility.png)

The native NVML sampler read counters before and after the kernel check. On H200 and B300 AC, corrected and uncorrected counts for both the volatile and aggregate windows were zero at both boundaries. On A40, all four queries returned NVML code 3, “Not Supported.” Across all three rentals, the PCIe replay count and the correctable and uncorrectable remapped-row counts read zero at both boundaries. The pending and failed remap flags were clear.

The Linux kernel-ring reader encountered the same boundary on all three pods: errno 1, “Operation not permitted.” The bundles contain its exit status, stdout and stderr. The number of host Xid events during these runs is unknown. A passing memory-pattern check and a denied log read can coexist in the same packet.

## Following a registry row back to its measurement

Each diagnostic allocation has a timings file, identity query, before/after snapshots, placement metadata and SHA-256 inventory. CUDA and NVML PCI addresses link the kernel and reliability readings within the rental. Inference at the same GPU model and data center may have used another physical device. The registry keeps those allocations distinct.

The verifier checks the inventory, launch geometry, sample count, positive event durations, final readback and log-source outcome. Running the registry builder replays the three diagnostic bundles and compares the resulting summaries with the archive before exporting JSON. [GPU Lottery registry](../registry/README.md) · [A40 packet](../../results/native-a40-2026-12-02/README.md) · [H200 and B300 AC packets](../../results/native-h200-b300-2026-12-02/README.md)
