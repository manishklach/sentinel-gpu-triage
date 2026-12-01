# Simultaneous bidirectional NVLink on two A100 SXM4 80 GB GPUs

Two Runpod GPUs connected by NV12 sustained **501.98 decimal GB/s aggregate**. Each GPU sent from a dedicated 64 MiB source buffer into a separate destination buffer on its peer. Two host threads started at a barrier, each using its own device and nonblocking CUDA stream and synchronizing after each copy. Their host-timed loops started 3.908 microseconds apart and overlapped for 12.000176 seconds. Aggregate throughput divides all completed payload bytes by the common 12.000240437-second wall-clock span.

| Direction | Copies under duplex load | One-way GB/s | Duplex GB/s | Change |
|---|---:|---:|---:|---:|
| GPU 0 → GPU 1 | 44,976 | 256.48 | 251.52 | −1.94% |
| GPU 1 → GPU 0 | 44,786 | 257.86 | 250.46 | −2.87% |

The [one-way measurements](../dual-a100-nvlink-2026-12-01/README.md) came from a separate Runpod placement with the same GPU model, NV12 topology, copy size and per-copy synchronization. This is a single comparison across rentals. The timing measures completed application transfers and includes host submission and synchronization.

## Payload counter reconciliation

For each direction, sum each endpoint’s after-minus-before payload counters over all 12 links. The two endpoints independently measure the same payload. Snapshots bracket setup and validation as well as the transfer loops.

| Direction | Application KiB | Sender TX KiB | Receiver RX KiB | TX / RX difference from application | Prior one-way TX / RX difference |
|---|---:|---:|---:|---:|---:|
| GPU 0 → GPU 1 | 2,947,547,136 | 2,947,547,136 | 2,947,547,136 | 0 / 0 KiB | +1 / −1 KiB |
| GPU 1 → GPU 0 | 2,935,095,296 | 2,935,095,294 | 2,935,095,300 | −2 / +4 KiB | +2 / 0 KiB |

Each receiver's entire final 64 MiB buffer matched its source's distinct deterministic pattern. The [public telemetry archive](telemetry.zip) includes both transfer records and loop timestamps, benchmark and capture source, 48 GPU sensor records, eight native host samples, before/after NVLink diagnostics and topology. Extract and run `sha256sum -c SHA256SUMS` to verify the public files.

The complete raw acquisition archive was downloaded before pod deletion. Its SHA-256 matched the digest from the pod, and all 60 inventoried files and per-device snapshot manifests passed checksum verification. The raw SHA-256 is `2403a0f804393c24ff8b6ebad23d6ce6030e49bda115748fd1166c33e67c5846`. The public archive omits raw machine diagnostics and redacts GPU UUIDs from link logs.
