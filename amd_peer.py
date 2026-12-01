"""Capture directional HIP transfers and replayable AMD SMI endpoint counters."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile
import time

from components import sampling

ROOT = Path(__file__).resolve().parent


def capture(path, binary, *args):
    with path.open("x") as stream:
        subprocess.run([ROOT / "build" / binary, *args], stdout=stream, check=True)
    return [json.loads(line) for line in path.read_text().splitlines()]


def endpoint(before, after, field):
    if before["status"] or after["status"]:
        return {"status": "unavailable"}
    if before["bdf"] != after["bdf"] or before["table_revision"] != after["table_revision"]:
        return {"status": "device or metrics revision changed"}
    revision, minor = before["table_revision"]
    if revision != 1 or minor < 4:
        return {"status": "unvalidated metrics layout"}
    first, last = before[field], after[field]
    if len(first) != len(last):
        return {"status": "link count changed"}
    deltas = []
    for a, b in zip(first, last):
        if (a is None) != (b is None) or (a is not None and b < a):
            return {"status": "availability changed or counter reset"}
        deltas.append(None if a is None else b - a)
    values = [x for x in deltas if x is not None]
    if not values:
        return {"status": "unavailable"}
    return {"status": "observed", "per_slot_vendor_KB": deltas, "total_vendor_KB": sum(values)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new evidence directory")
    dest = parser.parse_args().output
    dest.mkdir()
    bdfs = subprocess.check_output([ROOT / "build/hip-peer", "devices"], text=True).splitlines()
    metadata = {}
    phases = {}
    with sampling(dest, metadata):
        for phase in ("idle", "forward", "reverse", "duplex"):
            before = capture(dest / f"{phase}-before.jsonl", "amd-probe", *bdfs)
            topology = [x for x in before if x["type"] == "topology"]
            if len(topology) != 2 or not all(x.get("xgmi") for x in topology):
                raise RuntimeError("AMD SMI did not confirm xGMI in both directions")
            if phase == "idle":
                time.sleep(12)
                runs = []
            else:
                runs = capture(dest / f"{phase}-copies.jsonl", "hip-peer", phase)
            after = capture(dest / f"{phase}-after.jsonl", "amd-probe", *bdfs)
            a, b = [{x["gpu"]: x for x in snap if x["type"] == "metrics"} for snap in (before, after)]
            counters = {i: {f: endpoint(a[i], b[i], f) for f in ("read", "write")} for i in (0, 1)}
            transfers = []
            for r in runs:
                assert r["verified_bytes"] == r["bytes_per_copy"] and r["seconds"] >= 12
                size = r["copies"] * r["bytes_per_copy"]
                comparisons = {}
                for label, device in (("sender", r["src"]), ("receiver", r["dst"])):
                    for field, value in counters[device].items():
                        if value["status"] == "observed":
                            n = value["total_vendor_KB"]
                            comparisons[f"{label}_{field}"] = {str(scale): n * scale - size
                                                               for scale in (1000, 1024)}
                transfers.append(dict(bytes=size, GB_s=size / r["seconds"] / 1e9,
                                      src=r["src"], residual_bytes_by_scale=comparisons))
            phases[phase] = dict(counters=counters, transfers=transfers)
            if phase == "duplex":
                overlap = min(r["end_s"] for r in runs) - max(r["start_s"] for r in runs)
                if len(runs) != 2 or overlap < 11.9:
                    raise RuntimeError("Incomplete duplex overlap")
                phases[phase]["overlap_s"] = overlap
                span = max(r["end_s"] for r in runs) - min(r["start_s"] for r in runs)
                phases[phase]["aggregate_GB_s"] = sum(t["bytes"] for t in transfers) / span / 1e9
    if metadata.get("error") or not metadata.get("samples"):
        raise RuntimeError(f"Host sampling failed: {metadata}")
    (dest / "summary.json").write_text(json.dumps(dict(host=metadata, phases=phases), indent=2))
    for src in ("native/amd_probe.c", "native/hip_peer.c", "amd_peer.py"):
        (dest / Path(src).name).write_bytes((ROOT / src).read_bytes())
    files = sorted(dest.iterdir())
    (dest / "SHA256SUMS").write_text("".join(
        f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in files))
    bundle = dest.with_name(dest.name + ".tgz")
    with tarfile.open(bundle, "x:gz") as tar:
        tar.add(dest, arcname=dest.name)
    print(hashlib.sha256(bundle.read_bytes()).hexdigest(), bundle)


if __name__ == "__main__":
    main()
