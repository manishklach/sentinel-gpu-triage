"""Check GPM percentage scaling against a streaming device-copy payload."""
import json
from pathlib import Path
import sys
import time

import torch
import pynvml as nv

from decode_activity import ActivityWindow


def main(path):
    monitor = ActivityWindow()
    h = monitor.handle
    src = torch.ones(256 * 1024**2, dtype=torch.uint8, device="cuda")
    dest = torch.empty_like(src)
    dest.copy_(src)
    torch.cuda.synchronize()
    rows = []
    for copies in (0, 8192, 8192):
        monitor.begin()
        start = time.monotonic_ns()
        if copies:
            for _ in range(copies):
                dest.copy_(src)
        else:
            time.sleep(2)
        torch.cuda.synchronize()
        elapsed = time.monotonic_ns()-start
        rows.append(dict(copies=copies, elapsed_ns=elapsed, activity=monitor.finish()))
    assert torch.equal(src, dest)
    data = dict(bytes_per_copy=src.numel(), clock_mhz=nv.nvmlDeviceGetMaxClockInfo(h,nv.NVML_CLOCK_MEM),
                bus_bits=nv.nvmlDeviceGetMemoryBusWidth(h), rows=rows)
    monitor.close()
    path.write_text(json.dumps(data))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
