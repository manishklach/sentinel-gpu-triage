# Dual B200 NVLink transfer measurements

One Runpod B200 pair ran the 64 MiB CUDA peer-copy benchmarks in sequence, with fresh counter snapshots per mode. Each direction ran for 12 seconds, with per-copy synchronization. All four final receive buffers passed byte comparison. In duplex mode independent host threads and streams transferred concurrently for 12.000058 seconds.

| Mode | Placement | GPU 0 → 1 (GB/s) | GPU 1 → 0 (GB/s) |
|---|---|---:|---:|
| oneway | A100 NV12 | 256.48 | 257.86 |
| oneway | H200 NV18 | 357.54 | 360.97 |
| oneway | B300 NV18 | 652.28 | 650.54 |
| oneway | B200 NV18 | 632.94 | 634.23 |
| duplex | A100 NV12 | 251.52 | 250.46 |
| duplex | H200 NV18 | 365.83 | 346.16 |
| duplex | B300 NV18 | 661.36 | 661.33 |
| duplex | B200 NV18 | 647.98 | 648.13 |

Aggregate simultaneous throughput was **1296.11 GB/s on B200**, **1322.70 GB/s on B300**, **711.99 GB/s on H200** and **501.98 GB/s on A100**. These are decimal GB/s using both loops' total payload divided by their shared wall-clock span. One-way rates describe separate intervals. All four comparisons use identical benchmark and capture sources. H200, B200 and B300 each used one placement for both modes, while A100 used two placements. Link configurations and software stacks differ.

## Endpoint payload counters

Each value below is an endpoint's after-minus-before NVLink payload increase summed across links, minus the application payload, in KiB. Snapshots bracket setup and correctness verification as well as the timed copies.

| Mode | GPU pair | Forward sender TX | Forward receiver RX | Reverse sender TX | Reverse receiver RX |
|---|---|---:|---:|---:|---:|
| oneway | A100 | 1 | -1 | 2 | 0 |
| oneway | H200 | 0 | -1 | 1 | 0 |
| oneway | B300 | -4 | -4 | -4 | -4 |
| oneway | B200 | 0 | 0 | 1 | 1 |
| duplex | A100 | 0 | 0 | -2 | 4 |
| duplex | H200 | 0 | 0 | 0 | 0 |
| duplex | B300 | 0 | 0 | 0 | 0 |
| duplex | B200 | -1 | -1 | 0 | 0 |

The [summary](summary.json) gives the full B200 TX/RX increases, copy counts and measured times. The [public telemetry ZIP](telemetry.zip) contains benchmark and capture sources, both devices' sensor traces, host samples, topology, transfer records and available link logs. Extract and verify with `sha256sum -c SHA256SUMS`. Device UUIDs are redacted in public link logs and raw host diagnostics are retained privately. The full acquisition SHA-256 is `afa3a9b008a3e486e09ead0502e3f35b4724a9c84b5c2c0f73b6cc69303c8b21`. All 120 inventoried files and snapshot manifests were verified locally before deletion.

[B300 evidence](../dual-b300-nvlink-2026-12-01/README.md) · [H200 evidence](../dual-h200-nvlink-2026-12-01/README.md) · [A100 one-way evidence](../dual-a100-nvlink-2026-12-01/README.md) · [A100 duplex evidence](../dual-a100-duplex-2026-12-01/README.md)
