"""Poll native NVML observations on the host monotonic clock."""
from contextlib import contextmanager
import threading
import time

from bindings import library, telemetry

FIELDS = ("gpu_active_pct", "memory_active_pct", "vram_used_pct", "pcie.tx_kbps", "pcie.rx_kbps")


@contextmanager
def sample_device(period_ms):
    library("nvml")
    uuid = telemetry("0", "uuid")
    packet = {"uuid": uuid, "start_ns": time.monotonic_ns(), "samples": []}
    stop = threading.Event()
    samples = packet["samples"]
    errors = []

    def poll():
        try:
            while not stop.is_set():
                row = {"start_ns": time.monotonic_ns(), "values": {}, "errors": {}}
                probe = {"uuid": uuid, "time_ns": time.monotonic_ns()}
                try:
                    telemetry(uuid, "temperature.gpu")
                    probe["state"] = "healthy"
                except RuntimeError as exc:
                    reason = str(exc)
                    probe.update(state="failed" if "fallen off" in reason.lower() or "gpu is lost" in reason.lower() else "unobserved",
                                 error=reason)
                row["probe"] = probe
                for field in FIELDS:
                    try:
                        row["values"][field] = float(telemetry("0", field))
                    except RuntimeError as exc:
                        row["errors"][field] = str(exc)
                row["end_ns"] = time.monotonic_ns()
                samples.append(row)
                stop.wait(period_ms / 1000)
        except Exception as exc:
            errors.append(exc)

    worker = threading.Thread(target=poll)
    worker.start()
    try:
        yield packet
    finally:
        stop.set()
        worker.join()
        packet["end_ns"] = time.monotonic_ns()
    if errors:
        raise RuntimeError("NVML sampler failed") from errors[0]
