"""Replay CUDA 12.4 activity packets. Times use the CUPTI clock in nanoseconds."""
import argparse
import gzip
import json
import math
from collections import Counter
from pathlib import Path


def replay(path):
    events, marks = [], []
    version = dropped = None
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt") as stream:
        for line in stream:
            kind, *fields = line.rstrip("\n").split("\t")
            if kind == "version" and version is None:
                version = int(fields[0])
            elif kind == "dropped" and dropped is None:
                dropped = int(fields[0])
            elif kind == "mark":
                marks.append((fields[1], int(fields[2]), int(fields[0])))
            elif kind in ("kernel", "copy"):
                if len(fields) != (11 if kind == "kernel" else 7):
                    raise ValueError("Malformed activity")
                begin, end, device, stream_id = map(int, fields[:4])
                if begin <= 0 or end < begin or device != 0:
                    raise ValueError("Invalid single-device activity")
                events.append((begin, end, kind, fields[-1], stream_id))
            else:
                raise ValueError(f"Unexpected record {kind}")
    if version is None or dropped != 0 or not marks:
        raise ValueError("Missing header, boundaries, or lossless completion")
    phases = []
    for (label, batch, begin), (next_label, next_batch, end) in zip(marks, marks[1:]):
        if end <= begin:
            raise ValueError("Unordered boundaries")
        if label == "end" and next_label == "start":
            continue
        names = {("start","end"): "canary", ("start","decode"): "prefill",
                 ("decode","step_end"): "first_decode_step", ("step_end","end"): "remaining_decode"}
        phase = names.get((label,next_label))
        if not phase or batch != next_batch:
            raise ValueError("Unexpected phase sequence")
        selected = sorted(e for e in events if e[0] < end and e[1] > begin)
        kernels = [e for e in selected if e[2] == "kernel"]
        if not kernels:
            raise ValueError(f"Empty kernel window {phase}")
        if any(e[0] < begin or e[1] > end for e in selected):
            raise ValueError("Activity crosses synchronized boundary")
        cursor, busy = begin, 0
        times = Counter()
        for a,b,kind,name,_ in selected:
            busy += max(0,b-max(cursor,a))
            cursor = max(cursor,b)
            if kind == "kernel":
                times[name] += b-a
        durations = sorted(e[1]-e[0] for e in kernels)
        phases.append(dict(batch=batch, phase=phase, start_ns=begin, end_ns=end,
                           kernels=len(kernels), copies=len(selected)-len(kernels),
                           covered_ns=busy, uncovered_ns=end-begin-busy,
                           kernel_p50_ns=durations[math.ceil(.50*len(kernels))-1],
                           kernel_p95_ns=durations[math.ceil(.95*len(kernels))-1],
                           kernel_ns_by_name=dict(times.most_common())))
    if not phases or marks[0][0] != "start" or marks[-1][0] != "end":
        raise ValueError("Incomplete trace")
    return dict(cupti_version=version,dropped=dropped,phases=phases)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet", type=Path)
    print(json.dumps(replay(parser.parse_args().packet), indent=2))
