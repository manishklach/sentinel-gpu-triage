# Native C diagnostics on one Runpod A40

The CUDA Driver API check JIT-compiled the PTX kernel on the A40 in CA-MTL-1. After a warm-up, 32 launches each wrote 4 MiB of logical payload. CUDA-event durations ranged from 9.728 to 11.744 µs, with a median of 10.368 µs and a nearest-rank p95 of 11.520 µs. The final device-to-host readback checked 1,048,576 words with zero mismatches. Only the final pattern was checked. These are diagnostic launch timings for this allocation.

Both NVML snapshots reported zero PCIe replays, zero correctable and uncorrectable remapped rows, and zero pending/failure flags. All four ECC totals returned NVML status 3 (Not Supported). The Linux kernel-ring collector ran and returned errno 1 (Operation not permitted). No kernel event history was available from this container.

The first A40 attempt in EU-SE-1 failed to compile under strict C11 because the glibc dynamic symbol macro needed a feature declaration. That pod was terminated. The successful validation used the fixed source commit recorded in [placement.json](placement.json). Estimated GPU compute across both allocations was about $0.02 at $0.59/hour. Both deletions were confirmed.

The acquisition inventory and archive digest were checked before terminating the successful pod. The public bundle replaces the physical GPU UUID with an allocation-scoped alias and includes a new SHA-256 inventory. It retains all command outputs, exit statuses, stderr, source checksums, build information and timestamps.

From the repository root run `python results/verify_native_diagnostics.py results/native-a40-2026-12-02/bundle`. The verifier checks the inventory, device identities, timing count, launch geometry, correctness result, reliability fields and log-source outcome. [Bundle](bundle/) · [Replayed metrics](summary.json)
