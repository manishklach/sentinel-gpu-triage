"""Typed Linux ABI for the C triage, NVML and CUDA libraries."""
import ctypes as c
from functools import lru_cache
from pathlib import Path

BUILD = Path(__file__).resolve().parent / "build"
Row = c.c_double * 4
Answers = c.c_int64 * 1024
PHASE = ("throughput", "limit_w", "sm_clock_mhz", "throttle_fraction")


def bind(lib, name, result, *args):
    func = getattr(lib, "triage_" + name)
    func.restype = result
    func.argtypes = args


@lru_cache(None)
def library(kind):
    suffix = "" if kind == "core" else "_" + kind
    try:
        lib = c.CDLL(str(BUILD / f"libtriage{suffix}.so"))
    except OSError as exc:
        raise RuntimeError(f"Cannot load {kind} library. See README build instructions. {exc}") from exc
    if kind == "core":
        bind(lib, "diagnose", c.c_int, c.POINTER(Row), c.POINTER(c.c_double))
        bind(lib, "phase", c.c_char_p, c.POINTER(Row), c.c_size_t, c.c_uint64, c.c_double, Row)
        bind(lib, "reference", None, Answers)
    elif kind == "cuda":
        bind(lib, "canary", c.c_char_p, c.c_int, Answers)
        bind(lib, "workload_open", c.c_char_p)
        bind(lib, "workload_step", c.c_char_p)
        bind(lib, "workload_close", None)
    else:
        bind(lib, "nvml_init", c.c_char_p)
        bind(lib, "query", c.c_char_p, c.c_char_p, c.c_char_p, c.POINTER(c.c_char), c.c_uint)
        bind(lib, "set_limit", c.c_char_p, c.c_char_p, c.c_uint)
        bind(lib, "counter_sample", c.c_char_p, c.c_char_p, c.POINTER(c.c_ulonglong), c.POINTER(c.c_longlong))
        checked(lib.triage_nvml_init())
    return lib


def checked(error):
    if error is not None:
        raise RuntimeError(error.decode())


def telemetry(device, field):
    buf = c.create_string_buffer(256)
    checked(library("nvml").triage_query(device.encode(), field.encode(), buf, len(buf)))
    return buf.value.decode()


def counter_sample(device):
    ns, timestamp = c.c_ulonglong(), c.c_longlong()
    checked(library("nvml").triage_counter_sample(device.encode(), c.byref(ns), c.byref(timestamp)))
    return ns.value, timestamp.value


def rows(records, keys):
    result = (Row * len(records))()
    for i, record in enumerate(records):
        values = [record[k] for k in keys]
        if any(type(v) not in (int, float) for v in values):
            raise ValueError("Expected numeric measurements")
        result[i] = Row(*values)
    return result
