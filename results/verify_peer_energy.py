"""Verify a SENTINEL peer-energy acquisition and report gross device joules/GB."""
import argparse
import hashlib
import json
import math
import tarfile
from pathlib import Path


def integrated_power(samples, begin, end):
    """Trapezoidal integral of linearly interpolated NVML power observations."""
    joules = coverage = 0.0
    for (t0, p0), (t1, p1) in zip(samples, samples[1:]):
        a, b = max(t0, begin), min(t1, end)
        if a >= b or t1 - t0 > 2 or p0 is None or p1 is None:
            continue
        slope = (p1 - p0) / (t1 - t0)
        joules += (p0 + slope * ((a + b) / 2 - t0)) * (b - a)
        coverage += b - a
    return joules if math.isclose(coverage, end - begin, abs_tol=.001) else None


def phase_summary(row, power):
    name = row["phase"]
    sources = {"idle": [], "forward": [0], "reverse": [1], "duplex": [0, 1]}[name]
    transfers = row["transfers"]
    devices = row["devices"]
    assert [t["src"] for t in transfers] == sources
    assert [d["gpu"] for d in devices] == [0, 1]
    energies, watts, sampled = [], [], []
    for d in devices:
        duration = d["after_s"] - d["before_s"]
        energy = (d["after_mJ"] - d["before_mJ"]) / 1000
        assert duration >= 11.99 and energy > 0
        energies.append(energy)
        watts.append(energy / duration)
        sampled.append(integrated_power(power[d["gpu"]], d["before_s"], d["after_s"]))
    for t in transfers:
        assert t["copies"] > 0 and t["verified_bytes"] == row["bytes_per_copy"] == 64 << 20
        assert t["end_s"] - t["start_s"] >= 11.99
        assert all(d["before_s"] <= t["start_s"] <= t["end_s"] <= d["after_s"] for d in devices)
    if name == "duplex":
        assert min(t["end_s"] for t in transfers) - max(t["start_s"] for t in transfers) > 11.9
    gb = sum(t["copies"] * row["bytes_per_copy"] for t in transfers) / 1e9
    span = max(t["end_s"] for t in transfers) - min(t["start_s"] for t in transfers) if transfers else None
    return dict(phase=name, repeat=row["repeat"], gpu_J=energies, gpu_mean_W=watts,
                sampled_gpu_J=sampled, payload_GB=gb, throughput_GB_s=gb/span if span else None,
                pair_J_per_GB=sum(energies)/gb if gb else None)


def verify(bundle, digest):
    assert hashlib.sha256(bundle.read_bytes()).hexdigest() == digest
    with tarfile.open(bundle) as archive:
        files = {}
        for member in archive:
            if member.isdir():
                continue
            key = member.name.removeprefix("./")
            assert member.isfile() and key not in files
            files[key] = archive.extractfile(member).read()
    inventory = {}
    for line in files["SHA256SUMS"].decode().splitlines():
        expected, name = line.split("  ", 1)
        name = name.removeprefix("./")
        assert name not in inventory
        inventory[name] = expected
    assert inventory.keys() == files.keys() - {"SHA256SUMS"}
    for name, expected in inventory.items():
        assert hashlib.sha256(files[name]).hexdigest() == expected
    for gpu in (0, 1):
        for stage in ("before", "after"):
            manifest = json.loads(files[f"{gpu}/{stage}-manifest.json"])
            for item in manifest.values():
                if "file" in item:
                    assert inventory[f"{gpu}/{item['file']}"] == item["sha256"]
    power = [[], []]
    for line in files["gpu.jsonl"].splitlines():
        row = json.loads(line)
        reading = row["fields"]["power.draw"]
        power[row["device"]].append((row["t"], float(reading["value"]) if reading["status"] == "observed" else None))
    host = files["components.jsonl"].splitlines()
    assert len(host) == json.loads(files["sampling.json"])["samples"] > 0
    phases = [phase_summary(json.loads(line), power) for line in files["energy.jsonl"].splitlines()]
    order = ["idle", "forward", "reverse", "duplex"]
    assert [(r["repeat"], r["phase"]) for r in phases] == [(1,p) for p in order]+[(2,p) for p in reversed(order)]
    return dict(raw_sha256=digest, verified_files=len(inventory), phases=phases)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("sha256")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Verification requires assertions enabled")
    print(json.dumps(verify(args.bundle, args.sha256), indent=2))
