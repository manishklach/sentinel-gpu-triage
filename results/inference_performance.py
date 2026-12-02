"""Replay inference latency and device observations from token-energy evidence."""
import argparse
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean

if __package__:
    from .summarize_token_energy import summarize
else:
    from summarize_token_energy import summarize


def distribution(values):
    values = sorted(values)
    if not values:
        return None
    if any(not math.isfinite(x) or x < 0 for x in values):
        raise ValueError("Invalid observation")
    return dict(n=len(values), mean=mean(values), p50=values[math.ceil(.50*len(values))-1],
                p95=values[math.ceil(.95*len(values))-1], max=values[-1])


def report(packet):
    summary = summarize(packet)
    result = []
    for window in summary["windows"]:
        if window["phase"] != "request":
            continue
        batch = window["batch"]
        rows = [r for r in packet["runs"] if r["batch"] == batch]
        ttft, intervals, gaps = [], [], []
        metrics = defaultdict(list)
        failures = defaultdict(int)
        for r in rows:
            start, first, end = [r[key]["time_ns"] for key in ("start", "first", "end")]
            ttft.append((first-start)/1e6)
            gaps.append((end-first)/1e6)
            if "itl_ms" in r:
                if len(r["itl_ms"]) != len(r["ids"])-1:
                    raise ValueError("Incomplete token intervals")
                intervals.extend(r["itl_ms"])
            elif "sample_ms" in packet.get("protocol", {}):
                raise ValueError("Missing token intervals in performance packet")
            for sample in packet.get("samples", []):
                if start <= sample["start_ns"] <= sample["end_ns"] <= end:
                    for field, value in sample["values"].items():
                        metrics[field].append(value)
                    for field in sample["errors"]:
                        failures[field] += 1
        result.append(dict(batch=batch, aggregate_output_tokens_s=window["tokens_s"],
                           model_ttft_ms=distribution(ttft),
                           mean_decode_step_ms=sum(gaps)/sum(len(r["ids"])-1 for r in rows),
                           gpu_inter_token_ms=distribution(intervals),
                           device_samples={k: distribution(v) for k,v in metrics.items()},
                           unavailable_counts=dict(failures)))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet", type=Path)
    print(json.dumps(report(json.loads(parser.parse_args().packet.read_bytes())), indent=2))
