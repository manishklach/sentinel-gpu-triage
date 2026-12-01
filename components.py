"""Linux component measurements, in the namespace visible to the experiment."""
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import threading
import time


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


def collect(proc=Path("/proc"), cgroup=None, output_dir=Path(".")):
    specs = {"cpu_ticks": ("stat", parse_stat), "net": ("net/dev", parse_net),
             "block": ("diskstats", parse_disk), "vm": ("vmstat", counters),
             "meminfo": ("meminfo", counters)}
    for resource in ("cpu", "memory", "io"):
        specs[f"{resource}_pressure"] = (f"pressure/{resource}", str.strip)
    start = time.monotonic()
    result = {"utc": datetime.now(timezone.utc).isoformat(), "t": start,
              "clock_ticks_per_second": os.sysconf("SC_CLK_TCK")}
    for name, (source, parser) in specs.items():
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
    result = {}
    for family, globs in patterns.items():
        values = {str(p.relative_to(root)): read(p, str.strip) for g in globs for p in root.glob(g)}
        result[family] = {"status": "enumerated" if values else "no visible fields", "fields": values}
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
