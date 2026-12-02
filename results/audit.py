"""Validate archived trials with the same C calculations used during acquisition."""
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from results.packet_inventory import packet_paths
from experiment import summarize
from sentinel import check_answers, replay


def audit(packet):
    canary = packet["canary"]
    if canary["status"] in {"pass", "mismatch"}:
        checked = check_answers(canary["observed"])
        if checked["status"] != canary["status"] or checked["expected"] != canary["expected"]:
            raise ValueError("Canary status or CPU reference differs")
    phases = list(packet.get("phases", {}).values())
    if "phase" in packet:
        phases.append(packet["phase"])
    for phase in phases:
        calculated = summarize(phase["samples"], phase["iterations"], phase["elapsed_s"],
                               allow_invalid_fraction=packet.get("kind") == "software-paced negative control")
        if calculated.get("counter_error") != phase.get("counter_error"):
            raise ValueError("Counter quality differs from raw samples")
        keys = ["throughput", "limit_w", "sm_clock_mhz", "throttle_fraction"]
        if calculated.get("counter_error"):
            if phase["throttle_fraction"] is not None:
                raise ValueError("Invalid counter reported a usable fraction")
            keys[-1] = "raw_throttle_ratio"
        for key in keys:
            if not math.isclose(phase[key], calculated[key], rel_tol=1e-9, abs_tol=1e-12):
                raise ValueError(f"Stored {key} differs from raw samples")
    replayed = replay(packet)
    if packet.get("diagnosis") != replayed.get("diagnosis"):
        raise ValueError("Stored diagnosis differs from replay")


def main():
    files = packet_paths()
    failures = 0
    for path in files:
        try:
            audit(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, KeyError, TypeError, ValueError, RuntimeError) as exc:
            print(f"{path.relative_to(ROOT)}: {exc}", file=sys.stderr)
            failures += 1
    print(f"Audited {len(files)} packets; {failures} failed")
    return int(failures > 0 or not files)


if __name__ == "__main__":
    raise SystemExit(main())
