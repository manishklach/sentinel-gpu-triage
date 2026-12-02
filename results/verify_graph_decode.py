"""Verify a matched H200 decode bundle and replay its untraced and traced metrics."""
import gzip
import hashlib
import json
import math
from pathlib import Path
import sys


def verify(root):
    expected = {"runs.json", "eager.json.gz", "graph.json.gz"}
    lines = [line.split(maxsplit=1) for line in (root/"SHA256SUMS").read_text().splitlines()]
    if len(lines) != len(expected) or {name for _, name in lines} != expected:
        raise ValueError("Unexpected inventory")
    for digest, name in lines:
        if hashlib.sha256((root/name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Hash mismatch for {name}")
    data = json.loads((root/"runs.json").read_bytes())
    rows = data["rows"]
    assert data["gpu"] == "NVIDIA H200" and len(data["prompt"][0]) == 128
    assert [r["mode"] for r in rows] == ["eager","graph","graph","eager"] * 2
    assert all(r["ids"] == rows[0]["ids"] and len(r["ids"]) == 128 for r in rows)
    batch = data.get("batch", 1)
    assert batch in (1, 8) and len(data["prompt"]) == batch
    assert all(ids == data["prompt"][0] for ids in data["prompt"])
    for step in rows[0]["ids"]:
        tokens = [step] if batch == 1 else step
        assert len(tokens) == batch and all(type(t) is int and t >= 0 for t in tokens)
    result = {}
    for mode in ("eager", "graph"):
        runs = [r for r in rows if r["mode"] == mode]
        seconds = joules = 0
        intervals = []
        for r in runs:
            dt = (r["end"]["time_ns"]-r["start"]["time_ns"])/1e9
            energy = (r["end"]["mJ"]-r["start"]["mJ"])/1000
            assert dt > 0 and energy > 0 and len(r["step_ms"]) == 128
            assert all(math.isfinite(v) and v > 0 for v in r["step_ms"])
            seconds += dt
            joules += energy
            intervals.extend(r["step_ms"][1:])
        with gzip.open(root/(mode+".json.gz"), "rt", encoding="utf8") as f:
            events = json.load(f)["traceEvents"]
        kernels = sorted((e["ts"], e["ts"]+e["dur"]) for e in events if e.get("cat")=="kernel")
        assert kernels
        names = [e.get("name","") for e in events if e.get("cat") in ("cuda_runtime","cuda_driver")]
        assert any("GraphLaunch" in n for n in names) == (mode=="graph")
        gaps = []
        stop = kernels[0][1]
        for begin, end in kernels[1:]:
            if begin > stop:
                gaps.append(begin-stop)
            stop = max(stop,end)
        intervals.sort()
        tokens = sum(len(r["ids"]) for r in runs) * batch
        result[mode] = dict(tokens_s=tokens/seconds, J_token=joules/tokens,
            itl_p50_ms=intervals[math.ceil(.5*len(intervals))-1],
            itl_p95_ms=intervals[math.ceil(.95*len(intervals))-1],
            kernels=len(kernels), kernel_span_us=stop-kernels[0][0],
            between_kernel_gaps_us=sum(gaps), largest_gap_us=max(gaps,default=0))
    return result


if __name__ == "__main__":
    print(json.dumps(verify(Path(sys.argv[1])), indent=2))
