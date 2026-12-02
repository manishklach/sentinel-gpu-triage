# H200 and B300 SXM6 AC native diagnostic checks

One Runpod placement per model ran the same C collector revision and CUDA 12.4 build image as the A40 validation. The NVIDIA driver JIT-compiled the diagnostic PTX on each device. One warm-up preceded 32 timed launches, each with 4 MiB of logical stores. The final readback compared 1,048,576 output words against their expected values on each GPU. Both checks returned zero mismatches.

| Placement | Median GPU time (µs) | p95 GPU time (µs) | Range (µs) |
|---|---:|---:|---:|
| H200, US-NC-1 | 9.824 | 10.400 | 9.632–10.816 |
| B300 SXM6 AC, US-WA-2 | 9.696 | 11.104 | 8.832–12.128 |

Both placements exposed all four volatile/aggregate, corrected/uncorrected ECC counters. Every reading was zero before and after the kernel. Both endpoints of the measurement also returned zero PCIe replays, zero corrected and uncorrected remapped rows, and clear pending/failure flags. The earlier A40 placement returned unsupported for all four ECC totals. Both new containers returned EPERM when the collector attempted to read the kernel ring, leaving host event history unavailable.

The verifier checked each acquisition digest and file inventory, matched CUDA and NVML identities with the independent device query, confirmed the collector source hashes against the pinned commit and replayed the timings before pod deletion. The public bundles retain all files with the physical UUID replaced by an allocation-scoped alias and a fresh inventory. Both pods were confirmed absent at 18:07:22 UTC. Combined GPU compute estimated from the quoted rates and allocation lifetimes was about $0.20.

[H200 evidence](h200/bundle/) · [H200 placement](h200/placement.json) · [B300 AC evidence](b300-ac/bundle/) · [B300 AC placement](b300-ac/placement.json) · [Earlier A40 validation](../native-a40-2026-12-02/README.md)

From the repository root, run `python results/verify_native_diagnostics.py results/native-h200-b300-2026-12-02/h200/bundle`. Substitute `b300-ac` for the second bundle.
