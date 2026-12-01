# Component telemetry for GPU incidents

Each experiment writes `components.jsonl` in its machine-log directory. Each row records UTC, host monotonic time, and the collection duration. A separate thread samples immediately and waits two seconds between completed reads. Match rows to the packet's UTC phase boundaries or its monotonic GPU samples. Sampling is best effort and continues across warm-up and recovery. Short phases may contain few observations.

| Source | Fields and units | Scope and interpretation |
|---|---|---|
| CPU | Aggregate and per-logical-CPU ticks by mode, context switches, process creations, runnable and blocked tasks | Divide tick deltas by the recorded clock ticks per second. Guest ticks are already included in user/nice. |
| RAM and virtual memory | All visible meminfo fields, including available memory, cache, dirty/writeback pages, swap and huge pages; vmstat counters include paging, reclaim and faults | meminfo sizes use kernel kB (KiB); huge-page pool counts are counts. vmstat units vary by field. |
| Network | Per-interface RX/TX bytes, packets, errors, drops, FIFO and other driver counters | Network namespace view, including loopback and virtual NICs. For bytes/s, divide a same-interface counter delta by monotonic elapsed time. |
| Block storage | Per-device reads/writes, merges, sectors, time, outstanding I/O, weighted I/O time, and discard/flush fields where supplied | Sectors are 512 bytes; duration fields are milliseconds. Partitions and their parent device can report the same I/O. Output filesystem capacity and available space use bytes; inode availability is a count. |
| Resource pressure | CPU, memory and I/O PSI records | Raw kernel fields; averages are percentages over 10, 60 and 300 seconds, and total stalled time is microseconds. |
| Container resource controls | Current cgroup v2 CPU quota and throttling, memory usage/limit/events, per-device I/O and current PID count | Accepted only when cgroup membership can be verified. Linux-wide CPU or memory totals in a container can include unrelated work. |

Before and after the workload, `*-hardware.json` stores visible sysfs attributes with their paths and read status. These include InfiniBand port state, rate and counters; PCIe negotiated/max speed and width and AER error counts; EDAC memory-controller corrected/uncorrected counts; and hwmon temperatures, fans, power, voltage, current and alarms. Preserve the original attribute names and units; for example, fan inputs use RPM and power inputs generally use microwatts. For NVIDIA-specific HBM/ECC, row remapping, clock reasons, power state, GPU topology and NVLink errors, inspect the accompanying NVIDIA diagnostic logs. Field visibility varies with GPU generation, firmware and container privileges.

Use differences only for the same device and uninterrupted counter epoch. A counter decrease, disappearing device, hidden field or inaccessible source leaves a gap. Hardware snapshots bracket the workload and cannot establish the time of a transient event. The timeline provides context for triage; the existing power-cap classifier does not infer host fault causes from these counters.

### Workload and load monitoring

The generic `host.py` entry point records two streams. The fast `components.jsonl` stream includes one-, five- and fifteen-minute Linux load averages, runnable/total scheduling entities, per-CPU mode ticks, blocked tasks, per-CPU soft interrupts, IP/TCP/UDP counters, socket usage, buddy allocator free blocks by order, all visible vmstat and meminfo fields, and per-block-device I/O counters. Load averages smooth runnable and uninterruptible work; a short stress test can consume a core before the one-minute average moves appreciably.

The slower `sysfs.jsonl` stream samples before/after and at the configured interval, with UTC, monotonic time, and collection duration. It records CPU topology and online masks, cpufreq policies and governor, current and permitted frequencies (kHz), frequency residency and transitions, cpuidle usage/residency, per-node NUMA memory and page statistics, huge-page pools, block queue configuration, PCIe links and AER counters, hwmon and thermal-zone temperatures, exposed powercap energy counters, and RDMA ports. Files retain their kernel names and original values. A guest may expose CPU time and load while hiding physical clock residency and sensors. An empty family is recorded as such. The catalog selects documented read-only metrics; unrestricted traversal of sysfs would also encounter configuration and device-control interfaces.

### Source manuals

- [CPU frequency policies](https://docs.kernel.org/admin-guide/pm/cpufreq.html), [frequency statistics](https://docs.kernel.org/cpu-freq/cpufreq-stats.html) and [CPU idle states](https://docs.kernel.org/admin-guide/pm/cpuidle.html)
- [Linux procfs](https://docs.kernel.org/filesystems/proc.html) and [pressure stall information](https://docs.kernel.org/accounting/psi.html)
- [Network interface statistics](https://docs.kernel.org/networking/statistics.html) and [disk statistics](https://docs.kernel.org/admin-guide/iostats.html)
- [Cgroup v2 controllers](https://docs.kernel.org/admin-guide/cgroup-v2.html) and [hardware monitoring attributes](https://docs.kernel.org/hwmon/sysfs-interface.html)
- [PCIe advanced error reporting](https://docs.kernel.org/PCI/pcieaer-howto.html), [Linux RAS](https://docs.kernel.org/admin-guide/ras.html), and [InfiniBand kernel ABI](https://github.com/torvalds/linux/blob/master/Documentation/ABI/stable/sysfs-class-infiniband)
- [NVIDIA System Management Interface](https://docs.nvidia.com/deploy/nvidia-smi/index.html)
