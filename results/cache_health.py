"""Replay KV tensor payload and monitored availability alongside inference latency."""
import argparse
import json
import sys
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gpu_health import health_report
from results.inference_performance import report


def replay(packet):
    performance = report(packet)
    window = packet["health_window"]
    health = health_report(packet["samples"], window["uuid"], window["start_ns"],
                           window["end_ns"], packet["protocol"]["sample_ms"])
    by_batch = {}
    for run in packet["runs"]:
        batch = run["batch"]
        prefill = len(packet["prompt_ids"])
        final = prefill + len(run["ids"]) - 1
        sizes = {}
        for phase, expected in (("prefill", prefill), ("end", final)):
            cache = run["kv_cache"][phase]
            total = 0
            for layer in cache["layers"]:
                for role in ("key", "value"):
                    tensor = layer[role]
                    b, heads, positions, width = tensor["shape"]
                    if (b, positions, tensor["dtype"]) != (batch, expected, "torch.float16"):
                        raise ValueError("Unexpected FP16 cache shape or dtype")
                    size = b * heads * positions * width * 2
                    if min(heads,width) <= 0 or size != tensor["logical_bytes"]:
                        raise ValueError("Invalid cache tensor payload")
                    total += size
            if (not total or total != cache["logical_bytes"] or cache["positions_per_sequence"] != expected
                    or cache["bytes_per_cached_token"] != total / (batch*expected)):
                raise ValueError("Invalid cache totals")
            sizes[phase] = dict(bytes=total, positions_per_sequence=expected,
                                bytes_per_cached_token=cache["bytes_per_cached_token"], layers=len(cache["layers"]))
        if by_batch.setdefault(batch,sizes) != sizes:
            raise ValueError("Cache changed across fixed-size repeats")
    return dict(health=health, kv_cache=by_batch, performance=performance)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    print(json.dumps(replay(json.loads(parser.parse_args().evidence.read_bytes())), indent=2))
