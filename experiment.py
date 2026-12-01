"""Controlled single-GPU triage experiment. Intended for an exclusive Linux GPU."""
import argparse
from contextlib import contextmanager
import json
import math
import os
from pathlib import Path
import signal
import tempfile
import threading
import time
from datetime import datetime, timezone, timedelta
import bindings as native
from machine_logs import snapshot
from components import sampling

from sentinel import FIELDS, GPU_SENSORS, canary, replay, query


def utc():
    return datetime.now(timezone.utc).isoformat()


def set_limit(device, watts):
    native.checked(native.library("nvml").triage_set_limit(device.encode(), round(watts * 1000)))


def reading(device, field):
    result = query(device, field)
    if result["status"] != "observed":
        raise RuntimeError(f"{field}: {result['reason']}")
    return result["value"]


def sample(device):
    start = time.monotonic()
    counter_ns, source_us = native.counter_sample(device)
    timestamp = (start + time.monotonic()) / 2
    return {"t": timestamp, "cap_us": counter_ns / 1000, "counter_ns": counter_ns,
            "counter_timestamp_us": source_us,
            "gpu_sensors": {field: query(device, field) for field in GPU_SENSORS},
            "configured_w": float(reading(device, "power.limit")),
            "clock_mhz": float(reading(device, "clocks.current.sm")),
            "limit_w": float(reading(device, "enforced.power.limit"))}


def summarize(samples, iterations, elapsed, allow_invalid_fraction=False):
    configured = {s["configured_w"] for s in samples if "configured_w" in s}
    if len(configured) > 1:
        raise ValueError("Configured limit changed within a phase")
    data = native.rows(samples, ("t", "cap_us", "limit_w", "clock_mhz"))
    result = native.Row()
    error = native.library("core").triage_phase(data, len(data), iterations, elapsed, result)
    if allow_invalid_fraction and error == b"Counter delta outside measurement interval":
        return {"throughput": result[0], "limit_w": result[1], "sm_clock_mhz": result[2],
                "throttle_fraction": None, "raw_throttle_ratio": result[3],
                "counter_error": error.decode(), "elapsed_s": elapsed,
                "iterations": iterations, "samples": samples}
    if error:
        raise ValueError(error.decode())
    return dict(zip(native.PHASE, result), elapsed_s=elapsed, iterations=iterations, samples=samples)


def measure(device, seconds, step, evidence, allow_invalid_fraction=False):
    warmup = evidence["warmup"] = []
    started = time.monotonic()
    while time.monotonic() - started < 45:
        step()
        now = time.monotonic()
        if warmup and now - warmup[-1]["t"] < 0.5:
            continue
        warmup.append(sample(device))
        recent = warmup[-10:]
        if now - started >= 12 and len({(r["configured_w"], r["limit_w"]) for r in recent}) == 1:
            break
    else:
        raise ValueError("Power limits did not stabilize during warm-up")
    samples = evidence["samples"]
    failures = []
    stop = threading.Event()

    def monitor():
        try:
            while not stop.is_set():
                samples.append(sample(device))
                stop.wait(0.5)
        except Exception as exc:
            failures.append(exc)

    collector = threading.Thread(target=monitor)
    start = time.monotonic()
    collector.start()
    iterations = 0
    try:
        while time.monotonic() - start < seconds and not failures:
            step()
            iterations += 1
        elapsed = time.monotonic() - start
    finally:
        stop.set()
        collector.join()
        evidence.update(iterations=iterations, elapsed_s=time.monotonic() - start)
    if failures:
        raise failures[0]
    return dict(summarize(samples, iterations, elapsed, allow_invalid_fraction), warmup=warmup)


@contextmanager
def temporary_cap(device, watts, original, packet, save):
    if float(reading(device, "power.limit")) != original:
        raise RuntimeError("Configured limit changed before the requested write")
    packet["restoration"] = "pending"
    save()
    try:
        set_limit(device, watts)
        if abs(float(reading(device, "power.limit")) - watts) > 0.001:
            raise RuntimeError("Requested power limit could not be verified")
        yield
    finally:
        if float(reading(device, "power.limit")) != original:
            set_limit(device, original)
        if float(reading(device, "power.limit")) != original:
            raise RuntimeError("Original configured power limit could not be verified")
        packet["restoration"] = "verified"
        save()


def run(args, packet, save):
    packet["probe"] = {field: query(args.device, field) for field in FIELDS}
    device = reading(args.device, "uuid")
    if not device.startswith("GPU-"):
        raise ValueError("A full physical GPU UUID is required")
    packet["gpu"] = device
    os.environ["CUDA_VISIBLE_DEVICES"] = device
    packet["canary"] = canary(0)
    save()
    if packet["canary"]["status"] != "pass":
        raise ValueError("Integer correctness check failed; inspect the mismatch")
    import fcntl
    with (Path(tempfile.gettempdir()) / f"sentinel-{device}.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        original = float(reading(device, "power.limit"))
        if args.cap_watts is not None:
            minimum = float(reading(device, "power.min_limit"))
            if not minimum <= args.cap_watts < original:
                raise ValueError(f"Choose a cap from {minimum} W up to but below {original} W")
        sample(device)
        packet.update(original_limit_w=original, requested_limit_w=args.cap_watts)
        cuda = native.library("cuda")
        native.checked(cuda.triage_workload_open())

        def step():
            native.checked(cuda.triage_workload_step())

        def phase(name, delay=0):
            def paced_step():
                step()
                time.sleep(delay)

            evidence = {"phase": name, "samples": [], "started_utc": utc()}
            packet["attempt"] = evidence
            packet["phases"][name] = measure(device, args.seconds, paced_step if delay else step,
                                             evidence, allow_invalid_fraction=args.pace_ms is not None)
            packet["phases"][name].update(started_utc=evidence["started_utc"], ended_utc=utc())
            del packet["attempt"]
            save()

        try:
            phase("baseline")
            if args.control:
                packet["status"] = "complete"
                return
            if args.pace_ms is not None:
                phase("paced", args.pace_ms / 1000)
            else:
                with temporary_cap(device, args.cap_watts, original, packet, save):
                    phase("capped")
            phase("restored")
        finally:
            cuda.triage_workload_close()
    packet["diagnosis"] = replay(packet | {"status": "complete"})["diagnosis"]
    packet["status"] = "complete"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", default="0")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--cap-watts", type=float)
    mode.add_argument("--control", action="store_true", help="Measure a warmed baseline at the existing limit")
    mode.add_argument("--pace-ms", type=float, help="Insert a host delay after each GEMM in the middle phase")
    parser.add_argument("--seconds", type=int, default=20)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.seconds < 5 or (args.cap_watts is not None and
                            (not math.isfinite(args.cap_watts) or args.cap_watts <= 0)):
        parser.error("Use at least 5 seconds per phase and a positive finite cap")
    if args.pace_ms is not None and (not math.isfinite(args.pace_ms) or not 0 < args.pace_ms <= 100):
        parser.error("Use a finite pacing interval above zero and at most 100 ms")
    with args.output.open("x") as file:
        file.write("{}\n")
    packet = {"schema_version": 1, "source": "live", "started_utc": utc(),
              "status": "incomplete", "workload": "4096-square FP16 GEMM, iterations/s",
              "phases": {}, "canary": {"status": "not run"}}
    packet.update(kind="power-cap experiment", phase_seconds=args.seconds)
    if args.control:
        packet["kind"] = "unchanged-limit control"
    elif args.pace_ms is not None:
        packet.update(kind="software-paced negative control", pace_ms=args.pace_ms)

    def save():
        packet["updated_utc"] = utc()
        with tempfile.NamedTemporaryFile("w", dir=args.output.parent, delete=False) as f:
            json.dump(packet, f, indent=2, allow_nan=False)
        os.replace(f.name, args.output)

    def interrupt(signum, frame):
        raise KeyboardInterrupt(f"signal {signum}")

    log_dir = args.output.with_name(args.output.name + ".machine-logs")
    start = datetime.fromisoformat(packet["started_utc"])
    packet["machine_logs"] = {"directory": log_dir.name}

    def capture(stage, since):
        try:
            if stage == "before":
                log_dir.mkdir(mode=0o700)
            packet["machine_logs"][stage] = snapshot(log_dir, stage, args.device,
                                                     since.strftime("%Y-%m-%d %H:%M:%S"))
        except OSError as exc:
            packet["machine_logs"][stage] = {"error": str(exc)}

    signal.signal(signal.SIGTERM, interrupt)
    try:
        capture("before", start - timedelta(minutes=5))
        save()
        if "error" in packet["machine_logs"]["before"]:
            run(args, packet, save)
        else:
            packet["components"] = {}
            with sampling(log_dir, packet["components"]):
                run(args, packet, save)
    except (Exception, KeyboardInterrupt) as exc:
        packet["error"] = str(exc) or type(exc).__name__
    save()
    if not packet["machine_logs"].get("before", {}).get("error"):
        capture("after", start)
    save()
    print(f"{packet['status']}: {args.output}", packet.get("error", ""))
    return int(packet["status"] != "complete")


if __name__ == "__main__":
    raise SystemExit(main())
