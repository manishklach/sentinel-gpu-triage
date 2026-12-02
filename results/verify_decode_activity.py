"""Replay the decode packets, counter permissions and copy cross-check."""
import hashlib
import json
from pathlib import Path
import sys

from compare_graph_batches import report
from verify_graph_decode import verify

PEAK_GB_S = 4800  # NVIDIA H200 SXM published decimal GB/s.


def percentages(row):
    a = row["activity"]
    duration = (a["end_us"] - a["start_us"]) / 1e6
    assert duration > 0
    values = []
    for metric in ("2", "10"):
        field = a["gpm"][metric]
        value = field["value"]
        assert field["status"] == 0 and value is not None and 0 <= value <= 100
        values.append(value)
    return duration, *values


def main(root):
    report(root)
    for manifest in ("probe.sha256", "calibration.sha256"):
        digest, filename = (root/manifest).read_text().strip().split()
        assert hashlib.sha256((root/filename).read_bytes()).hexdigest() == digest
    print("| Model | Batch | Mode | SM busy % | DRAM BW % | Estimated GB/s | Traced gaps ms/step |")
    print("|---|---:|---|---:|---:|---:|---:|")
    for model, batch, mode, sm, bw, gaps in measurements(root):
        print(f"| {model} | {batch} | {mode} | {sm:.2f} | {bw:.2f} | "
              f"{bw*PEAK_GB_S/100:.1f} | {gaps:.3f} |")
    calibration = json.loads((root/"calibration.json").read_bytes())
    for row in calibration["rows"]:
        _, sm, bw = percentages(row)
        demand = 2*row["copies"]*calibration["bytes_per_copy"]/row["elapsed_ns"]
        print(f"Copy count {row['copies']}, payload read+write {demand:.1f} GB/s, "
              f"GPM {bw:.2f}% ({bw*PEAK_GB_S/100:.1f} GB/s estimated), SM {sm:.2f}%")


def measurements(root):
    for model in ("0.5B","7B"):
        for batch in (1,8):
            folder = root/f"batch-{batch}"/model
            modes = verify(folder)
            rows = json.loads((folder/"runs.json").read_bytes())["rows"]
            for mode, stats in modes.items():
                windows = [percentages(r) for r in rows if r["mode"] == mode]
                total = sum(t for t,_,_ in windows)
                sm = sum(t*s for t,s,_ in windows)/total
                bw = sum(t*b for t,_,b in windows)/total
                yield model, batch, mode, sm, bw, stats["between_kernel_gaps_us"]/1000


if __name__ == "__main__":
    main(Path(sys.argv[1]))
