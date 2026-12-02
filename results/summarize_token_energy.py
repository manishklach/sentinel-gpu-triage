"""Validate token-energy evidence and pool ratios by batch and inference window."""
import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path


def validate_ids(ids):
    if not isinstance(ids, list) or not ids or any(type(i) is not int or i < 0 for i in ids):
        raise ValueError("Expected a nonempty list of token IDs")


def delta(begin, end):
    elapsed = (end["time_ns"] - begin["time_ns"]) / 1e9
    joules = (end["mJ"] - begin["mJ"]) / 1000
    if elapsed <= 0 or joules < 0:
        raise ValueError("Counter reset or non-increasing timestamp")
    return elapsed, joules


def summarize(evidence):
    protocol = evidence.get("protocol", dict(prompt_tokens=128, output_tokens=256,
                                            batches=[1, 8], repeats=2))
    validate_ids(evidence["prompt_ids"])
    if len(evidence["prompt_ids"]) != protocol["prompt_tokens"]:
        raise ValueError("Prompt length differs from protocol")
    batches = protocol["batches"]
    expected = [(r + 1, b) for r in range(protocol["repeats"])
                for b in (batches if r % 2 == 0 else reversed(batches))]
    rows = evidence["runs"]
    if len(rows) != len(expected):
        raise ValueError("Incomplete run sequence")
    accum = defaultdict(list)
    idle_s, idle_j = delta(*evidence["idle"])
    previous = evidence["idle"][1]
    for row, (repeat, batch) in zip(rows, expected):
        validate_ids(row["ids"])
        length = len(row["ids"])
        if (row["batch"] != batch or row.get("repeat", repeat) != repeat or
                length != protocol["output_tokens"] or length < 2):
            raise ValueError("Run differs from protocol")
        delta(previous, row["start"])
        previous = row["end"]
        for phase, a, b, n in (("prefill", "start", "first", 1),
                                ("decode", "first", "end", length - 1),
                                ("request", "start", "end", length)):
            seconds, joules = delta(row[a], row[b])
            if phase != "prefill" and joules == 0:
                raise ValueError("Energy counter did not advance")
            accum[batch, phase].append((seconds, joules, n * batch))
    summary = []
    for (batch, phase), samples in accum.items():
        seconds, joules, tokens = map(sum, zip(*samples))
        summary.append(dict(batch=batch, phase=phase, repeats=len(samples), output_tokens=tokens,
                            elapsed_s=seconds, gpu_J=joules, mean_W=joules / seconds,
                            tokens_s=tokens / seconds, J_per_output_token=joules / tokens,
                            repeat_J_per_token=[j/n for _, j, n in samples]))
    return dict(gpu=evidence["gpu"], model=evidence["model"], revision=evidence["revision"],
                idle_W=idle_j/idle_s, windows=summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--sha256", help="expected digest from the acquisition host")
    args = parser.parse_args()
    raw = args.evidence.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if args.sha256 and args.sha256.lower() != digest:
        parser.error("SHA-256 mismatch")
    print(json.dumps(dict(sha256=digest, **summarize(json.loads(raw))), indent=2))
