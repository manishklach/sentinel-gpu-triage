# Dual A100 NVLink energy per transferred GB

Two A100 SXM4 80 GB GPUs on one Runpod NV12 placement ran 12-second idle, forward, reverse and concurrent 64 MiB peer-copy phases twice, reversing the order in the second pass. The C workload matched CUDA to NVML by PCI address, recorded both device energy counters in millijoules immediately around each phase, and verified each final receive buffer after the closing reads. Idle keeps both CUDA contexts and buffers allocated. This measures gross GPU energy during the window. CPU, networking equipment, cooling and other system power are outside the measurement.

![Combined device power and gross joules per GB for both passes](energy.png)

| Pass | Phase | GPU 0 J | GPU 1 J | Pair mean W¹ | Payload GB | GB/s | Pair J/GB |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | idle | 1,058.779 | 1,055.424 | 176.008 | 0.000 | — | — |
| 1 | forward | 1,997.912 | 1,601.587 | 299.693 | 3,145.392 | 262.116 | 1.144 |
| 1 | reverse | 1,668.951 | 2,056.110 | 310.169 | 3,145.460 | 262.118 | 1.184 |
| 1 | duplex | 2,351.843 | 2,369.787 | 393.154 | 6,016.377 | 501.358 | 0.785 |
| 2 | duplex | 2,334.296 | 2,386.062 | 393.051 | 6,041.475 | 503.453 | 0.781 |
| 2 | reverse | 1,664.238 | 2,097.389 | 313.223 | 3,148.748 | 262.393 | 1.195 |
| 2 | forward | 2,017.052 | 1,699.718 | 309.476 | 3,152.506 | 262.705 | 1.179 |
| 2 | idle | 1,114.470 | 1,086.844 | 183.267 | 0.000 | — | — |

¹ Sum of each GPU's energy difference divided by its own elapsed time. Each transferred byte counts once. Aggregate throughput uses the shared wall-clock transfer span. The gross J/GB denominator is decimal GB and the numerator includes both GPUs. Idle energy is reported separately without subtracting it from the loaded phases.

The [phase summary](summary.json) includes integrals of sampled GPU power when the samples bracket the energy window without gaps above two seconds. Both signals come from the GPU driver. Sampling cadence, sensor averaging and counter update timing can affect agreement. These measurements describe this one pair and workload.

[Public telemetry and exact benchmark source](telemetry.zip) include the timestamped energy endpoints, verified transfer counts, sampled power and clocks, host samples and link snapshots. Extract and run `sha256sum -c SHA256SUMS` for public files. The full acquisition archive also retains machine diagnostics. Replay a raw bundle with `python3 results/verify_peer_energy.py full.tgz SHA256`. Build the native workload with `make build/peer-energy` on a Linux CUDA development machine. It requires exactly two visible peer-capable GPUs that expose NVML total energy.

Full archive SHA-256: `4c035c49146458e39ae72d31b462b6c4457cdef1724c3bbe627b3460c703197a`. Verified 60 inventoried files.

Pooling the active phases by payload gives **1.176 J/GB one-way** and **0.783 J/GB simultaneous**, a 33.4% reduction. Fifteen of sixteen device-phase power integrations covered the full counter window; their energies agreed with the counter deltas within 1.2%. The final idle window on GPU 0 lacked full power-sample coverage.
