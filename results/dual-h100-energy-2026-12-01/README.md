# Dual H100 NVLink energy per transferred GB

Two H100 SXM 80 GB GPUs on one Runpod NV18 placement ran 12-second idle, forward, reverse and concurrent 64 MiB peer-copy phases twice, reversing the order in the second pass. The C workload matched CUDA to NVML by PCI address, recorded both device energy counters in millijoules immediately around each phase, and verified each final receive buffer after the closing reads. Idle keeps both CUDA contexts and buffers allocated. This measures gross GPU energy during the window. CPU, networking equipment, cooling and other system power are outside the measurement.

| Pass | Phase | GPU 0 J | GPU 1 J | Pair mean W¹ | Payload GB | GB/s | Pair J/GB |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | idle | 1,377.656 | 1,414.147 | 232.425 | 0.000 | — | — |
| 1 | forward | 2,439.051 | 2,297.074 | 394.267 | 4,543.203 | 378.600 | 1.042 |
| 1 | reverse | 2,255.312 | 2,494.531 | 395.516 | 4,548.505 | 379.037 | 1.044 |
| 1 | duplex | 2,869.435 | 2,908.671 | 480.993 | 8,905.078 | 742.073 | 0.649 |
| 2 | duplex | 2,865.543 | 2,912.374 | 481.085 | 8,900.984 | 741.738 | 0.649 |
| 2 | reverse | 2,262.734 | 2,483.715 | 395.239 | 4,548.505 | 379.041 | 1.044 |
| 2 | forward | 2,452.234 | 2,293.619 | 395.169 | 4,538.908 | 378.241 | 1.046 |
| 2 | idle | 1,386.658 | 1,425.608 | 234.136 | 0.000 | — | — |

¹ Sum of each GPU's energy difference divided by its own elapsed time. Each transferred byte counts once. Aggregate throughput uses the shared wall-clock transfer span. The gross J/GB denominator is decimal GB and the numerator includes both GPUs. Idle energy is reported separately without subtracting it from the loaded phases.

The [phase summary](summary.json) includes integrals of sampled GPU power when the samples bracket the energy window without gaps above two seconds. Both signals come from the GPU driver. Sampling cadence, sensor averaging and counter update timing can affect agreement. These measurements describe this one pair and workload.

[Public telemetry and exact benchmark source](telemetry.zip) include the timestamped energy endpoints, verified transfer counts, sampled power and clocks, host samples and link snapshots. Extract and run `sha256sum -c SHA256SUMS` for public files. The full acquisition archive also retains machine diagnostics. Replay a raw bundle with `python3 results/verify_peer_energy.py full.tgz SHA256`. Build the native workload with `make build/peer-energy` on a Linux CUDA development machine. It requires exactly two visible peer-capable GPUs that expose NVML total energy.

Full archive SHA-256: `5a3e5acc72b6db00a930e0ed57a9547ab3e5b74b8b6cf039672bbdc7c89f266d`. Verified 60 inventoried files.

## A100 and H100 comparison

![Pair power and energy per copied GB for A100 and H100](comparison.png)

| Pair | Mode | Mean pair watts | Pooled GB/s | Gross J/GB |
|---|---|---:|---:|---:|
| A100 | idle | 179.6 | — | — |
| A100 | one-way | 308.1 | 262.33 | 1.176 |
| A100 | simultaneous | 393.1 | 502.41 | 0.783 |
| H100 | idle | 233.3 | — | — |
| H100 | one-way | 395.0 | 378.73 | 1.044 |
| H100 | simultaneous | 481.0 | 741.91 | 0.649 |

H100 used 37.8% less gross GPU energy per GB in simultaneous mode than in the pooled one-way phases. Each pooled rate uses total completed bytes and summed transfer spans. Watts are the arithmetic mean of equal-nominal-duration phase means. Sampled-power integration covered 16 of 16 H100 device-phase windows; the largest absolute difference from the device energy counter was 3.1%. Both readings originate in NVML. These are single placements with different link counts (A100 NV12, H100 NV18). [A100 baseline](../dual-a100-energy-2026-12-01/README.md)
