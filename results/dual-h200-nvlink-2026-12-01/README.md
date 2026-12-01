# Dual H200 NVLink under one-way and simultaneous load

One Runpod H200 pair reported NV18 between GPUs. On December 1, 2026, it ran the one-way benchmark first and the simultaneous benchmark second, with separate before/after snapshots for each. CUDA peer access succeeded in both directions. The 64 MiB peer copies and capture driver used the same sources as the A100 trials. Each direction ran for 12 seconds and checked its final destination buffer byte for byte.

| Mode | Direction | A100 GB/s | H200 GB/s | H200 vs A100 | H200 TX / RX minus application (KiB) |
|---|---|---:|---:|---:|---:|
| oneway | 0 → 1 | 256.48 | 357.54 | +39.4% | +0 / -1 |
| oneway | 1 → 0 | 257.86 | 360.97 | +40.0% | +1 / +0 |
| duplex | 0 → 1 | 251.52 | 365.83 | +45.4% | +0 / +0 |
| duplex | 1 → 0 | 250.46 | 346.16 | +38.2% | +0 / +0 |

The simultaneous H200 loops overlapped for 12.000132 seconds. Combined throughput was **711.99 GB/s** versus **501.98 GB/s** on A100 (+41.8%). Aggregate throughput uses total completed bytes divided by the wall-clock span from first start to last completion. TX and RX residuals use endpoint payload-counter deltas summed over every link, compared independently with the copied bytes. Snapshots also bracket setup and final verification.

Both H200 modes used the same placement. The [one-way A100](../dual-a100-nvlink-2026-12-01/README.md) and [duplex A100](../dual-a100-duplex-2026-12-01/README.md) runs used separate NV12 placements. These are single-trial workload comparisons across different machines and link counts.

## Evidence

The [summary](summary.json) records timings, copy counts, counter deltas and inventory size. The [public bundle](telemetry.zip) contains benchmark and capture sources, per-device sensors, native host samples, transfer records, and available NVLink/topology logs for each mode. Extract it and run `sha256sum -c SHA256SUMS`. The complete raw acquisition was downloaded and verified against the pod's digest before deletion, including all 120 inventoried files and each snapshot manifest. Public logs omit raw host diagnostics and redact GPU UUIDs.

Full raw archive SHA-256: `a0016438dfcc4ddad65cb7054934ef608f57f80e5d3b0e4ea3a2c6d89c8ac996`.
