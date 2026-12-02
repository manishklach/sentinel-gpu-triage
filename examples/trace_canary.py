"""Seven identical pointwise launches with a known integer answer."""
import ctypes
import sys
import torch

library = ctypes.CDLL(sys.argv[1])
values = torch.zeros(1024, device="cuda", dtype=torch.int32)
torch.cuda.synchronize()
library.trace_open(sys.argv[2].encode())
library.trace_mark(b"start", 1)
for _ in range(7):
    values.add_(1)
torch.cuda.synchronize()
library.trace_mark(b"end", 1)
library.trace_close()
assert values.cpu().tolist() == [7] * 1024
