# Loaded native collector trial on Graviton

On December 1, 2026, SENTINEL ran on an Amazon Linux 2023 `t4g.micro` in Sydney with standard CPU credits and an encrypted 8 GiB gp3 root disk. The guest built the CPython 3.9 AArch64 extension at revision `9ffaa8789efb731223465124334001646e4c482e`. Every fast sample identifies the C component backend. Six successive invocations of the bundled mixed workload completed with exit code zero.

| Measurement | Result |
|---|---:|
| Fast samples / sysfs snapshots | 40 / 14 |
| First-to-last sample interval | 39.67 s |
| Aggregate guest CPU ticks in user / system / steal / I/O wait | 4.88% / 1.45% / 60.14% / 13.34% |
| Available memory across samples | 624.27–666.34 MiB |
| Workload CPU time across six child processes | 6.19 s |
| Application file bytes submitted | 30 MiB |
| Whole-device read / written bytes from guest block counters | 7,270,400 / 5,537,792 |
| Application TCP payload / loopback interface TX | 1,679,360 / 1,702,648 bytes |

The workload touches a 32 MiB arena, hashes it repeatedly, issues synchronized temporary-file writes and sends data over TCP loopback. The run captured substantial guest-reported steal time. This trace alone cannot determine its cause. Application file writes, whole-device block counters and interface counters measure different layers. The ENA snapshot contains cumulative counters at the end of the run; there is no start snapshot for calculating ENA event deltas.

The guest exposed CPU topology, PCIe attributes, NUMA, huge pages and block queues. The sysfs scan found no visible CPUFreq, CPUIdle, thermal-zone, hwmon sensor, RDMA, EDAC or powercap fields. The full time series retain each family's visibility status.

### Evidence

- [Fast component samples](components.jsonl) and [sysfs samples](sysfs.jsonl)
- [Run manifest](manifest.json), [per-workload receipts](workload.jsonl), [ENA counters](ena-end.json) and [derived summary](summary.json)

The downloaded archive passed a SHA-256 comparison against the guest's digest. The summary records that digest for the original transfer archive. These files contain the collected metric values; the bootstrap, SSH material and AWS resource identifiers are excluded.
