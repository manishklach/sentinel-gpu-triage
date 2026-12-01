"""Record Linux host telemetry for a fixed window or the lifetime of a command."""
import argparse
import json
import math
from pathlib import Path
import subprocess
import time
from datetime import datetime, timezone

from components import collect, hardware_snapshot, local_cgroup


def utc():
    return datetime.now(timezone.utc).isoformat()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--label", default="host trace")
    parser.add_argument("--interval", type=float, default=2)
    parser.add_argument("--sysfs-interval", type=float, default=15)
    parser.add_argument("--seconds", type=float)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    cmd = args.command[1:] if args.command[:1] == ["--"] else args.command
    if bool(cmd) == (args.seconds is not None):
        parser.error("Choose --seconds or a workload command after --")
    if any(not math.isfinite(v) or v <= 0 for v in (args.interval, args.sysfs_interval, args.seconds or 1)) or args.seconds == 0:
        parser.error("Durations must be finite and positive")
    args.output.mkdir(mode=0o700)
    cg = local_cgroup()
    manifest = args.output / "manifest.json"
    meta = {"source": "Linux host", "label": args.label, "started_utc": utc(), "interval_s": args.interval,
            "samples": 0, "requested_s": args.seconds, "status": "incomplete"}
    manifest.write_text(json.dumps(meta, indent=2))
    child = None
    try:
        with (args.output / "components.jsonl").open("x") as out, (args.output / "sysfs.jsonl").open("x") as hw:
            last_hw = float("-inf")
            def sample(stage):
                nonlocal last_hw
                row = collect(cgroup=cg, output_dir=args.output)
                row["stage"] = stage
                out.write(json.dumps(row, separators=(",", ":")) + "\n")
                out.flush()
                meta["samples"] += 1
                if stage != "during" or time.monotonic() - last_hw >= args.sysfs_interval:
                    snapshot = hardware_snapshot()
                    snapshot["stage"] = stage
                    hw.write(json.dumps(snapshot, separators=(",", ":")) + "\n")
                    hw.flush()
                    last_hw = time.monotonic()

            sample("before")
            start = time.monotonic()
            if cmd:
                child = subprocess.Popen(cmd)
                meta["workload_started_utc"] = utc()
            while True:
                if child is not None:
                    try:
                        meta["workload_exit_code"] = child.wait(timeout=args.interval)
                        meta["workload_exit_observed_utc"] = utc()
                        break
                    except subprocess.TimeoutExpired:
                        pass
                else:
                    remaining = args.seconds - (time.monotonic() - start)
                    if remaining <= 0:
                        break
                    time.sleep(min(args.interval, remaining))
                    if time.monotonic() - start >= args.seconds:
                        break
                sample("during")
            sample("after")
        meta["status"] = "complete"
    finally:
        if child is not None and child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
        meta["ended_utc"] = utc()
        manifest.write_text(json.dumps(meta, indent=2))
    return meta.get("workload_exit_code", 0)


if __name__ == "__main__":
    raise SystemExit(main())
