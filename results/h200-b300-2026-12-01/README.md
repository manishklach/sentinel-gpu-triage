# H200 and B300 single-GPU SENTINEL trials

On December 1, 2026, SENTINEL ran a known-answer GPU check, a control workload and an attempted power-cap intervention on each of two Runpod GPUs. All four packets passed the known-answer check and offline C replay. Both drivers rejected the lower limit with `Insufficient Permissions`. Read-back confirmed the original limit on each GPU. These trials supply loaded baselines and document a permission boundary. They provide no measurement of slowdown under a reduced cap.

| Device | Control throughput (GEMM/s) | Intervention baseline (GEMM/s) | Original / requested limit | Packets and telemetry |
|---|---:|---:|---|---|
| NVIDIA H200 | 5,467.71 | 5,474.19 | 700 / 490 W | [Control](h200/control.json) · [Intervention](h200/intervention.json) · [Archive](h200/telemetry.zip) |
| NVIDIA B300 SXM6 PC | 12,218.60 | 12,214.44 | 1,100 / 770 W | [Control](b300/control.json) · [Intervention](b300/intervention.json) · [Archive](b300/telemetry.zip) |

Each packet has 12 native Linux component samples at a configured two-second interval. Extract the device archive and follow the packet's machine log directory to the component time series and before/after manifests. The series includes the CPU, memory, disk, network and hardware counters visible inside the pod. GPU diagnostics, topology and NVLink queries returned output. PCIe log collection was unavailable, the kernel ring buffer was inaccessible, and kernel and GPU service journals returned no entries. Each manifest records its source's collection status. Public copies omit machine identifiers and selected raw system logs.

Throughput is specific to this workload, host and software stack. The two devices used different container images and CUDA stacks, with one control run per device. For incident triage, the control and intervention baseline on the same device are the closest comparison.

Both source bundles passed transfer and log checksum verification before pod deletion. At the quoted rates, provisioning through confirmed deletion cost approximately $0.23 for H200 and $0.18 for B300 in GPU time.
