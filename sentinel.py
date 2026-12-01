"""Local GPU incident triage. Run python sentinel.py --help."""
import argparse
import json
import ctypes as c
import bindings as native
from datetime import datetime, timezone
from pathlib import Path


FIELDS = ("uuid", "name", "driver_version", "power.draw", "enforced.power.limit",
          "clocks.current.sm", "clocks_event_reasons_counters.sw_power_capping")


def query(device, field):
    try:
        return {"status": "observed", "value": native.telemetry(device, field)}
    except RuntimeError as exc:
        return {"status": "unavailable", "reason": str(exc)}


def canary(device):
    answers = native.Answers()
    native.checked(native.library("cuda").triage_canary(device, answers))
    return dict(check_answers(list(answers)), cuda_index=device)


def check_answers(observed):
    answers = native.Answers()
    native.library("core").triage_reference(answers)
    expected = list(answers)
    return {"test": "int64 square plus three", "elements": len(expected),
            "status": "pass" if observed == expected else "mismatch",
            "expected": expected, "observed": observed}


def diagnose(phases):
    data = native.rows([phases[name] for name in ("baseline", "capped", "restored")], native.PHASE)
    loss = c.c_double()
    verdict = native.library("core").triage_diagnose(data, c.byref(loss))
    if verdict < 0:
        raise ValueError("Invalid phase measurement")
    return {"finding": "power-cap slowdown supported" if verdict else "inconclusive",
            "throughput_loss_percent": round(loss.value, 2)}


def replay(record):
    if record.get("status") == "incomplete":
        return record
    if record.get("kind") == "unchanged-limit control":
        phase = record.get("phase") or record.get("phases", {}).get("baseline")
        if phase is None and not record.get("error"):
            raise ValueError("Control packet lacks a measured baseline")
        return record
    phases = record["phases"]
    if record.get("kind") == "software-paced negative control":
        phases = dict(phases, capped=phases["paced"])
        invalid = [name for name in ("baseline", "paced", "restored")
                   if phases[name].get("counter_error")]
        if invalid:
            loss = 100 * (1 - phases["paced"]["throughput"] / phases["baseline"]["throughput"])
            return dict(record, diagnosis={"finding": "insufficient telemetry",
                        "invalid_counter_phases": invalid, "throughput_loss_percent": round(loss, 2)})
    return dict(record, diagnosis=diagnose(phases))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("probe").add_argument("--device", default="0")
    commands.add_parser("canary").add_argument("--device", type=int, default=0)
    commands.add_parser("report").add_argument("record", type=Path)
    args = parser.parse_args()
    if args.command == "probe":
        result = {field: query(args.device, field) for field in FIELDS}
    elif args.command == "canary":
        try:
            result = canary(args.device)
        except (ImportError, RuntimeError, AssertionError, ValueError) as exc:
            result = {"status": "unavailable", "reason": str(exc)}
    else:
        try:
            result = replay(json.loads(args.record.read_text(encoding="utf-8-sig")))
        except (OSError, RuntimeError, ValueError, TypeError, KeyError) as exc:
            parser.error(f"Invalid incident record: {exc}")
    print(json.dumps({"generated_utc": datetime.now(timezone.utc).isoformat(),
                      "command": args.command, "result": result}, indent=2))
    return int(args.command == "canary" and result["status"] != "pass")


if __name__ == "__main__":
    raise SystemExit(main())
