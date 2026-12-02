"""Poll native NVML observations on the host monotonic clock."""
from contextlib import contextmanager
import threading
import time

from bindings import library, telemetry

FIELDS = ("gpu_active_pct", "memory_active_pct", "vram_used_pct", "pcie.tx_kbps", "pcie.rx_kbps")


@contextmanager
def sample_device(period_ms):
    library("nvml")
    stop = threading.Event()
    samples = []
    errors = []

    def poll():
        try:
            while not stop.is_set():
                row = {"start_ns": time.monotonic_ns(), "values": {}, "errors": {}}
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
        yield samples
    finally:
        stop.set()
        worker.join()
    if errors:
        raise RuntimeError("NVML sampler failed") from errors[0]
