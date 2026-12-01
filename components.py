"""Linux component measurements, in the namespace visible to the experiment."""
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import threading
import time

try:
    from build import _linux_metrics
except ImportError:
    _linux_metrics = None


CPU = "user nice system idle iowait irq softirq steal guest guest_nice".split()
NET = [f"{direction}_{key}" for direction, names in (
    ("rx", "bytes packets errors dropped fifo frame compressed multicast"),
    ("tx", "bytes packets errors dropped fifo collisions carrier compressed"))
    for key in names.split()]
DISK = ("reads reads_merged sectors_read read_ms writes writes_merged sectors_written write_ms "
        "in_flight io_ms weighted_io_ms discards discards_merged sectors_discarded discard_ms "
        "flushes flush_ms").split()


def parse_stat(raw):
    result = {}
    for line in raw.splitlines():
        key, *values = line.split()
        if key == "cpu" or (key.startswith("cpu") and key[3:].isdigit()):
            result[key] = dict(zip(CPU, map(int, values)))
        elif key in ("ctxt", "processes", "procs_running", "procs_blocked"):
            result[key] = int(values[0])
    return result


def parse_net(raw):
    result = {}
    for line in raw.splitlines()[2:]:
        name, values = line.rsplit(":", 1)
        result[name.strip()] = dict(zip(NET, map(int, values.split())))
    return result


def parse_disk(raw):
    result = {}
    for line in raw.splitlines():
        _, _, device, *fields = line.split()
        result[device] = dict(zip(DISK, map(int, fields)))
    return result


def counters(raw):
    return {name.rstrip(":"): int(value) for name, value, *_ in
            (line.split() for line in raw.splitlines())}


def protocols(raw):
    lines = raw.splitlines()
    result = {}
    if len(lines) % 2:
        raise ValueError("Incomplete network protocol record")
    for i in range(0, len(lines), 2):
        name, *keys = lines[i].split()
        group, *values = lines[i + 1].split()
        if name != group or len(keys) != len(values):
            raise ValueError("Protocol counter layout changed")
        result[name.rstrip(":")] = dict(zip(keys, map(int, values)))
    return result


def read(path, parse):
    try:
        return {"status": "observed", "values": parse(path.read_text())}
    except (OSError, ValueError, IndexError) as exc:
        return {"status": "unavailable", "reason": str(exc)}


def local_cgroup(proc=Path("/proc"), root=Path("/sys/fs/cgroup")):
    try:
        for line in (proc / "self/cgroup").read_text().splitlines():
            if line.startswith("0::"):
                relative = Path(line[3:].lstrip("/"))
                candidates = [root] if ".." in relative.parts else [root / relative, root]
                for path in candidates:
                    try:
                        members = (path / "cgroup.procs").read_text().split()
                    except OSError:
                        continue
                    if str(os.getpid()) in members:
                        return path
    except OSError:
        pass
    return None


def load_average(raw):
    one, five, fifteen, tasks, *_ = raw.split()
    runnable, total = tasks.split("/")
    return {"load_1m": float(one), "load_5m": float(five), "load_15m": float(fifteen),
            "runnable_entities": int(runnable), "total_entities": int(total)}


def collect(proc=Path("/proc"), cgroup=None, output_dir=Path(".")):
    specs = {"cpu_ticks": ("stat", parse_stat), "net": ("net/dev", parse_net),
             "block": ("diskstats", parse_disk), "vm": ("vmstat", counters),
             "meminfo": ("meminfo", counters), "ip_tcp_udp": ("net/snmp", protocols),
             "tcp_ip_extended": ("net/netstat", protocols), "socket_usage": ("net/sockstat", str.strip),
             "socket_usage_v6": ("net/sockstat6", str.strip), "softirq": ("softirqs", str.strip),
             "scheduler_load": ("loadavg", load_average), "buddyinfo": ("buddyinfo", str.strip)}
    for resource in ("cpu", "memory", "io"):
        specs[f"{resource}_pressure"] = (f"pressure/{resource}", str.strip)
    start = time.monotonic()
    result = {"utc": datetime.now(timezone.utc).isoformat(), "t": start,
              "component_backend": "c" if _linux_metrics is not None else "python",
              "clock_ticks_per_second": os.sysconf("SC_CLK_TCK")}
    if _linux_metrics is not None:
        result.update(_linux_metrics.proc_tables(os.fspath(proc)))
    for name, (source, parser) in specs.items():
        if name not in result:
            result[name] = read(proc / source, parser)
    result["cgroup_v2"] = ({"status": "observed", "fields":
        {key: read(cgroup / key, str.strip) for key in ("cpu.stat", "cpu.max", "memory.current",
         "memory.max", "memory.events", "io.stat", "pids.current")}}
        if cgroup else {"status": "unavailable", "reason": "Current cgroup v2 directory unverified"})
    try:
        fs = os.statvfs(output_dir)
        result["output_filesystem"] = {"status": "observed", "available_bytes": fs.f_bavail * fs.f_frsize,
                                       "total_bytes": fs.f_blocks * fs.f_frsize, "available_inodes": fs.f_favail}
    except (OSError, AttributeError) as exc:
        result["output_filesystem"] = {"status": "unavailable", "reason": str(exc)}
    result["collection_s"] = time.monotonic() - start
    return result


def hardware_snapshot(root=Path("/sys")):
    started = time.monotonic()
    patterns = {
        "rdma": ["class/infiniband/*/ports/*/counters/*", "class/infiniband/*/ports/*/state",
                 "class/infiniband/*/ports/*/rate"],
        "temperatures_power_fans": ["class/hwmon/hwmon*/name"] +
            [f"class/hwmon/hwmon*/{sensor}*_{field}" for sensor in ("temp", "power", "fan", "in", "curr")
             for field in ("input", "label", "alarm")],
        "edac_memory": ["devices/system/edac/mc/mc*/ce_count", "devices/system/edac/mc/mc*/ue_count"],
        "pcie": [f"bus/pci/devices/*/{field}" for field in
                 ("current_link_speed", "current_link_width", "max_link_speed", "max_link_width",
                  "aer_dev_correctable", "aer_dev_nonfatal", "aer_dev_fatal")],
    }
    base = "devices/system/cpu"
    patterns.update({
        "cpufreq": [f"{base}/cpufreq/policy*/{field}" for field in
                    ("affected_cpus", "scaling_driver", "scaling_governor", "scaling_cur_freq",
                     "cpuinfo_cur_freq", "scaling_min_freq", "scaling_max_freq", "cpuinfo_min_freq",
                     "cpuinfo_max_freq", "stats/time_in_state", "stats/total_trans")],
        "cpuidle": [f"{base}/cpu*/cpuidle/state*/{f}" for f in ("name", "usage", "time", "latency", "disable")],
        "cpu_topology": [f"{base}/{f}" for f in ("online", "offline", "possible", "present")] +
                        [f"{base}/cpu*/topology/{f}" for f in ("physical_package_id", "core_id", "thread_siblings_list")],
        "numa": [f"devices/system/node/node*/{f}" for f in ("numastat", "vmstat", "meminfo", "cpulist")],
        "hugepages": [f"kernel/mm/hugepages/hugepages-*/{f}" for f in
                      ("nr_hugepages", "free_hugepages", "resv_hugepages", "surplus_hugepages")],
        "thermal_zones": [f"class/thermal/thermal_zone*/{f}" for f in ("type", "temp", "trip_point_*_temp")],
        "powercap": [f"class/powercap/*/{f}" for f in ("name", "energy_uj", "max_energy_range_uj")],
        "block_queue": [f"block/*/queue/{f}" for f in ("logical_block_size", "physical_block_size",
                        "rotational", "nr_requests", "scheduler", "read_ahead_kb")],
    })
    result = {"utc": datetime.now(timezone.utc).isoformat(), "t": started}
    for family, globs in patterns.items():
        if _linux_metrics is not None:
            values = _linux_metrics.sysfs_fields(os.fspath(root), globs)
        else:
            values = {str(p.relative_to(root)): read(p, str.strip) for g in globs for p in root.glob(g)}
        result[family] = {"status": "enumerated" if values else "no visible fields", "fields": values}
    result["collection_s"] = time.monotonic() - started
    return result


@contextmanager
def sampling(directory, metadata, interval=2):
    stop = threading.Event()
    metadata.update(file="components.jsonl", interval_s=interval, samples=0)

    def worker():
        try:
            cgroup = local_cgroup()
            with (directory / metadata["file"]).open("x", encoding="utf-8") as stream:
                while True:
                    stream.write(json.dumps(collect(cgroup=cgroup, output_dir=directory), separators=(",", ":")) + "\n")
                    stream.flush()
                    metadata["samples"] += 1
                    if stop.wait(interval):
                        break
        except (OSError, ValueError, AttributeError) as exc:
            metadata["error"] = str(exc)

    thread = threading.Thread(target=worker, name="component-telemetry")
    thread.start()
    try:
        yield
    finally:
        stop.set()
        thread.join()
