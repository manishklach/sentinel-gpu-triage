# Two A100 SXM4 80 GB GPUs over NVLink

SENTINEL measured sequential, one-direction-at-a-time CUDA peer copies on a two-GPU Runpod placement on December 1, 2026. The topology matrix identified the GPU pair as NV12. CUDA reported peer access in both directions. Each measured loop issued one 64 MiB device-to-device copy and synchronized before issuing the next. Each direction used a different deterministic pattern and verified the entire final destination buffer byte for byte.

| Direction | Copies | Seconds | Payload (decimal TB) | Wall-clock throughput (decimal GB/s) |
|---|---:|---:|---:|---:|
| GPU 0 → GPU 1 | 45,863 | 12.000059 | 3.077814 | 256.48 |
| GPU 1 → GPU 0 | 46,109 | 12.000068 | 3.094323 | 257.86 |

### Independent fabric measurements

For each device and direction, subtract the before counter from the after counter and sum over 12 links. The snapshots bracket both transfer loops plus setup and verification.

| GPU | NVLink TX increase (KiB) | NVLink RX increase (KiB) |
|---|---:|---:|
| 0 | 3,005,677,569 | 3,021,799,424 |
| 1 | 3,021,799,426 | 3,005,677,567 |

The application issued 3,005,677,568 KiB forward and 3,021,799,424 KiB in reverse. Each endpoint's measured change was within 2 KiB of the application total. The two rates describe separate intervals. Simultaneous bidirectional throughput was not measured.

### Evidence

The [telemetry archive](telemetry.zip) contains the CUDA benchmark and capture driver, source revision, transfer records, 88 device sensor records (44 per GPU), 13 native Linux component samples, and before/after topology and NVLink logs where available. Each direction checked the final 64 MiB destination buffer. Recompute GB/s as copies × bytes per copy ÷ seconds ÷ 1,000,000,000. Extract the archive and run `sha256sum -c SHA256SUMS` from its root to verify its files.

The full acquisition bundle was downloaded and verified against the pod's SHA-256 before termination. Verification covered all 60 inventoried files, both devices' snapshot manifests, payload checks, native sampling and independent NVLink counter deltas. Its SHA-256 is `781906b36bbe212a0621841637c15e75b895f438e8289529c94836f8cd4fe69b`. The public archive omits raw machine diagnostics and redacts GPU UUIDs from link logs.
