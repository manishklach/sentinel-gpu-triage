# Hardware trial method

The December 1, 2026 runs used Linux RunPod containers, the repository's native CUDA build, and single physical GPUs. The workload repeatedly multiplies 4096-square FP16 matrices through cuBLAS and synchronizes each iteration. Throughput is completed multiplications per wall-clock second. The correctness check compares 1,024 int64 CUDA answers with the C reference.

## Trial series

| Packet prefix | Workload and interpretation |
|---|---|
| rtx3090-first, rtx3090-baseline | Separate Community allocations. Both baseline measurements rejected a changing enforced limit before a cap write. The second packet includes the rejected samples. |
| rtx3080ti-001, l4-001 | Attempted a cap near 70% of the configured limit. The Community RTX 3080 Ti and Secure L4 each completed the baseline and denied the write. Both runners verified the original setting. |
| rtx3080ti-002 through the initial control series, l4-002 through the initial control series | Repeated unchanged-limit controls on the respective allocations. Requested measurement windows cycle through 15, 30, and 45 seconds. These repetitions measure within-allocation variation. |
| RTX 3080 Ti and L4 paced series | Each middle phase sleeps for 1, 2, or 3 ms after every synchronized GEMM. The baseline and recovery phases omit the sleep. This creates a slowdown with known software origin. Check the packet's revision, phase measurements, and pace_ms where available. |

The earlier RTX 3070 smoke test built the CUDA code and matched all 1,024 answers. Only its console result was retained, so it is excluded from the packet tables.

## Interpretation

The published archive retains incomplete attempts. Read the error, the last attempted phase and restoration status before drawing conclusions. When a driver-derived counter advances faster than its measured wall-time interval, strict acquisition rejects that interval. Later paced trials preserve independently measured throughput and label the counter unusable. The raw ratio remains in the packet. A classifier abstention provides no evidence that it can recognize a real power-cap slowdown.

Published packets omit physical GPU UUIDs. Trial numbers identify acquisition order within each series. New ranges identify runner revisions and may leave gaps during restarts. The per-GPU statistics describe the recorded allocations and workload. Establishing positive detection on hardware requires a platform permitting a verified power-limit change.

Run `make test` and `python3 results/audit.py` from the repository root to check the decision rule and recompute packet measurements. The [results index](RESULTS.md) summarizes the archived trials.
