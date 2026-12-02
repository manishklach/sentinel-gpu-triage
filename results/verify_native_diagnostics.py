"""Verify an archived one-GPU native diagnostics validation bundle."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from statistics import median


def check(ok, message):
    if not ok:
        raise ValueError(message)


def verify(folder):
    inventory = {}
    for line in (folder / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        check(Path(name).name == name and name not in inventory, "Invalid inventory name")
        check(hashlib.sha256((folder/name).read_bytes()).hexdigest() == digest, name)
        inventory[name] = digest
    check(set(inventory) == {p.name for p in folder.iterdir()} - {"SHA256SUMS"}, "Incomplete inventory")

    def rows(name):
        return [json.loads(line) for line in (folder/(name+".ndjson")).read_text().splitlines()]

    def status(name):
        return int((folder/(name+".status")).read_text())

    identity, = csv.DictReader((folder/"identity.csv").read_text().splitlines(), skipinitialspace=True)
    snapshots = {}
    for name in ("before","after"):
        inv, snap = rows(name)
        check(status(name)==0 and inv=={"kind":"nvml_inventory","devices":1}, "NVML inventory")
        check(snap["kind"]=="nvml_snapshot" and snap["uuid"]==identity["uuid"], "NVML identity")
        check(snap["pci_bus_id"].lower()==identity["pci.bus_id"].lower(), "NVML PCI identity")
        for field in ("ecc_volatile_corrected","ecc_volatile_uncorrected","ecc_aggregate_corrected",
                      "ecc_aggregate_uncorrected","pcie_replay_count","correctable_remapped_rows",
                      "uncorrectable_remapped_rows","remap_pending","remap_failed"):
            v=snap[field]
            check((type(v) is int and v>=0) or (isinstance(v,dict) and v["nvml_code"]!=0 and v["status"]),field)
        snapshots[name]=snap
    inv, kernel = rows("kernel")
    check(status("kernel")==0 and inv=={"kind":"cuda_inventory","devices":1}, "CUDA inventory")
    check(kernel["kind"]=="write_pattern" and kernel["name"]==identity["name"], "CUDA identity")
    def pci(value):
        return tuple(int(x,16) for x in value.replace(".",":").split(":"))
    check(pci(kernel["pci_bus_id"])==pci(identity["pci.bus_id"]), "CUDA PCI identity")
    timings=sorted(kernel["elapsed_ms"])
    check(len(timings)==32 and all(math.isfinite(t) and t>0 for t in timings),"CUDA event durations")
    words=kernel["threads_per_block"]*kernel["blocks"]
    check(words==kernel["final_words_checked"]==1048576 and
          kernel["logical_store_bytes_per_launch"]==4*words and kernel["final_mismatches"]==0,"Kernel correctness")
    logs=rows("ring")
    if status("ring")==0:
        check(logs[-1]["kind"]=="log_summary" and logs[-1]["matches"]==len(logs)-1,"Log count")
    else:
        check(len(logs)==1 and logs[0]["kind"]=="log_unavailable","Missing log error")
    return dict(gpu=kernel["name"],median_ms=median(timings),p95_ms=timings[30],min_ms=timings[0],
                max_ms=timings[-1],before=snapshots["before"],after=snapshots["after"],ring=logs[-1])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle",type=Path)
    print(json.dumps(verify(parser.parse_args().bundle),indent=2))
