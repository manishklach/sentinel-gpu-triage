# Dual B300 SXM6 PC NVLink transfer measurements

One Runpod B300 pair ran the 64 MiB CUDA peer-copy benchmarks in sequence, with fresh counter snapshots per mode. Each direction ran for 12 seconds, with per-copy synchronization. All four final receive buffers passed byte comparison. In duplex mode independent host threads and streams transferred concurrently for 12.000044 seconds.

| Mode | Placement | GPU 0 → 1 (GB/s) | GPU 1 → 0 (GB/s) |
|---|---|---:|---:|
| oneway | A100 NV12 | 256.48 | 257.86 |
| oneway | H200 NV18 | 357.54 | 360.97 |
| oneway | B300 NV18 | 652.28 | 650.54 |
| duplex | A100 NV12 | 251.52 | 250.46 |
| duplex | H200 NV18 | 365.83 | 346.16 |
| duplex | B300 NV18 | 661.36 | 661.33 |

Aggregate simultaneous throughput was **1322.70 GB/s on B300**, **711.99 GB/s on H200** and **501.98 GB/s on A100**. These are decimal GB/s using both loops' total payload divided by their shared wall-clock span. One-way rates describe separate intervals. All three comparisons use identical benchmark and capture sources. H200 and B300 each used one placement for both modes, while A100 used two placements. Link configurations and software stacks differ.

## Endpoint payload counters

Each value below is an endpoint's after-minus-before NVLink payload increase summed across links, minus the application payload, in KiB. Snapshots bracket setup and correctness verification as well as the timed copies.

| Mode | GPU pair | Forward sender TX | Forward receiver RX | Reverse sender TX | Reverse receiver RX |
|---|---|---:|---:|---:|---:|
| oneway | A100 | 1 | -1 | 2 | 0 |
| oneway | H200 | 0 | -1 | 1 | 0 |
| oneway | B300 | -4 | -4 | -4 | -4 |
| duplex | A100 | 0 | 0 | -2 | 4 |
| duplex | H200 | 0 | 0 | 0 | 0 |
| duplex | B300 | 0 | 0 | 0 | 0 |

Replaying all 18 payload links gives a forward application total of 7,827,376,570,368 bytes and a reverse total of 7,806,438,604,800 bytes in one-way mode. In each direction, sender TX and receiver RX agree with each other and fall exactly 4,096 bytes below the application total. All four simultaneous endpoint differences are zero. Each counter snapshot brackets both directions and setup/validation, with whole-KiB readings per link. The archive cannot determine the cause. A discriminating follow-up would take repeated settled snapshots around each isolated direction and vary the copy count to see whether the offset stays fixed or scales.

The [summary](summary.json) gives the full B300 TX/RX increases, copy counts and measured times. The [public telemetry ZIP](telemetry.zip) contains benchmark and capture sources, both devices' sensor traces, host samples, topology, transfer records and available link logs. Extract and verify with `sha256sum -c SHA256SUMS`. Device UUIDs are redacted in public link logs and raw host diagnostics are retained privately. The full acquisition SHA-256 is `5fe3dcd8d5cd7cef93e1d84d0ef5b2a6b341e1b4201c24650e69ee044e4ed143`. All 120 inventoried files and snapshot manifests were verified locally before deletion.

[H200 evidence](../dual-h200-nvlink-2026-12-01/README.md) · [A100 one-way evidence](../dual-a100-nvlink-2026-12-01/README.md) · [A100 duplex evidence](../dual-a100-duplex-2026-12-01/README.md)
