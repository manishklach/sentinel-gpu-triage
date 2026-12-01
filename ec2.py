"""Collect a bounded Linux guest telemetry trace on an EC2 instance."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import time
from urllib.request import build_opener, ProxyHandler, Request, HTTPRedirectHandler

from components import collect, local_cgroup, read


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def identity():
    # Contact only the local EC2 metadata service. The token stays in this process.
    base = "http://169.254.169.254/latest/"
    client = build_opener(ProxyHandler({}), NoRedirect())
    try:
        req = Request(base + "api/token", method="PUT",
                      headers={"X-aws-ec2-metadata-token-ttl-seconds": "60"})
        with client.open(req, timeout=2) as response:
            token = response.read(4096).decode()
        req = Request(base + "dynamic/instance-identity/document",
                      headers={"X-aws-ec2-metadata-token": token})
        with client.open(req, timeout=2) as response:
            doc = json.load(response)
        return {"status": "observed", **{key: doc[key] for key in
                ("instanceId", "instanceType", "region", "availabilityZone")}}
    except (OSError, ValueError, KeyError) as exc:
        return {"status": "unavailable", "reason": str(exc)}


def ena_counters(interface):
    try:
        proc = subprocess.run(["ethtool", "-S", interface], capture_output=True,
                              text=True, timeout=2)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"status": "unavailable", "reason": str(exc)}
    if proc.returncode:
        return {"status": "unavailable", "reason": proc.stderr.strip() or f"exit {proc.returncode}"}
    values = {}
    for line in proc.stdout.splitlines():
        key, sep, value = line.strip().partition(":")
        if sep and ("allowance" in key or key == "ena_srd_mode") and value.strip().isdigit():
            values[key] = int(value)
    return {"status": "observed" if values else "no visible fields", "values": values}


def devices(root=Path("/sys")):
    interfaces = [p.name for p in sorted((root / "class/net").glob("*"))
                  if (p / "device/driver").resolve().name == "ena"]
    disks = {}
    for p in sorted((root / "block").glob("nvme*n*")):
        disks[p.name] = {field: read(p / "device" / field, str.strip)
                         for field in ("model", "serial")}
    return interfaces, disks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="new directory on the target filesystem")
    parser.add_argument("--seconds", type=int, default=60)
    parser.add_argument("--interval", type=int, default=2)
    parser.add_argument("--identity", action="store_true", help="include selected IMDSv2 instance attributes")
    args = parser.parse_args()
    if min(args.seconds, args.interval) < 1:
        parser.error("duration and interval must be positive")
    args.output.mkdir(mode=0o700)
    interfaces, disks = devices()
    metadata = {"format_version": 1, "source": "Linux guest", "ena_interfaces": interfaces,
                "nvme_devices": disks, "requested_seconds": args.seconds, "interval_s": args.interval,
                "instance": identity() if args.identity else {"status": "not requested"},
                "started_utc": datetime.now(timezone.utc).isoformat(), "status": "incomplete", "samples": 0}
    manifest = args.output / "manifest.json"
    manifest.write_text(json.dumps(metadata, indent=2))
    cg = local_cgroup()
    deadline = time.monotonic() + args.seconds
    try:
        with (args.output / "components.jsonl").open("x") as stream:
            while True:
                started = time.monotonic()
                row = collect(cgroup=cg, output_dir=args.output)
                row["ena"] = {nic: ena_counters(nic) for nic in interfaces}
                row["collection_s"] = time.monotonic() - started
                stream.write(json.dumps(row, separators=(",", ":")) + "\n")
                stream.flush()
                metadata["samples"] += 1
                time.sleep(max(0, min(started + args.interval, deadline) - time.monotonic()))
                if time.monotonic() >= deadline:
                    break
        metadata["status"] = "complete"
    finally:
        metadata["ended_utc"] = datetime.now(timezone.utc).isoformat()
        manifest.write_text(json.dumps(metadata, indent=2))
    print(f"Captured {metadata['samples']} samples in {args.output}")


if __name__ == "__main__":
    main()
