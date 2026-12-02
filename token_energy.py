"""Measure gross single-GPU energy during fixed-length greedy generation."""
import argparse
import ctypes as C
import json
import time
from contextlib import nullcontext
from pathlib import Path

import torch
import transformers
from transformers import AutoModelForCausalLM, AutoTokenizer

MODEL = "Qwen/Qwen2.5-0.5B"
REVISION = "060db6499f32faf8b98477b0a26969ef7d8b9987"
PROMPT = "Explain how to measure the energy used by a GPU during language model inference. "
OUTPUT = 256


def counter():
    lib = C.CDLL("libnvidia-ml.so.1")
    def check(status):
        if status:
            raise RuntimeError(f"NVML call failed with status {status}")
    check(lib.nvmlInit_v2())
    count = C.c_uint()
    check(lib.nvmlDeviceGetCount_v2(C.byref(count)))
    if count.value != 1:
        raise RuntimeError("Exactly one NVML-visible GPU is required for index-based energy reads")
    handle = C.c_void_p()
    check(lib.nvmlDeviceGetHandleByIndex_v2(0, C.byref(handle)))
    def read():
        torch.cuda.synchronize()
        mj = C.c_ulonglong()
        begin = time.monotonic_ns()
        check(lib.nvmlDeviceGetTotalEnergyConsumption(handle, C.byref(mj)))
        return {"mJ": mj.value, "time_ns": (begin + time.monotonic_ns()) // 2}
    return read


@torch.inference_mode()
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--revision", default=None, help="model commit SHA")
    parser.add_argument("--prompt-tokens", type=int, default=128)
    parser.add_argument("--output-tokens", type=int, default=OUTPUT)
    parser.add_argument("--batches", nargs="+", type=int, default=[1, 8])
    parser.add_argument("--repeats", type=int, default=2)
    parser.add_argument("--idle-seconds", type=int, default=5)
    parser.add_argument("--output", type=Path, help="new raw JSON evidence file")
    parser.add_argument("--trace-library", type=Path, help="optional CUPTI collector shared library")
    parser.add_argument("--trace-output", type=Path, help="new raw activity TSV")
    parser.add_argument("--step-boundary", action="store_true", help="synchronize after the first decode step for paired control and trace runs")
    parser.add_argument("--kv-cache", action="store_true", help="capture standard per-layer KV tensor metadata")
    parser.add_argument("--performance", action="store_true",
                        help="record GPU token-completion events and poll the native NVML library")
    parser.add_argument("--sample-ms", type=int, default=200)
    args = parser.parse_args()
    if args.sample_ms <= 0:
        parser.error("--sample-ms must be positive")
    if bool(args.trace_library) != bool(args.trace_output) or (args.trace_library and not args.step_boundary):
        parser.error("trace collection requires --trace-library, --trace-output and --step-boundary")
    tracer = None
    revision = args.revision or (REVISION if args.model == MODEL else None)
    if not revision or len(revision) != 40 or any(c not in "0123456789abcdef" for c in revision):
        parser.error("supply a pinned model revision")
    if min(args.batches + [args.prompt_tokens, args.repeats, args.idle_seconds]) < 1 or args.output_tokens < 2:
        parser.error("counts must be positive with at least two output tokens")
    if len(set(args.batches)) != len(args.batches):
        parser.error("batch sizes must be distinct")
    if args.output and args.output.exists():
        parser.error("output path already exists")
    if torch.cuda.device_count() != 1:
        raise ValueError("One exclusively allocated GPU is required")
    torch.manual_seed(0)
    read = counter()
    tokenizer = AutoTokenizer.from_pretrained(args.model, revision=revision)
    model = AutoModelForCausalLM.from_pretrained(args.model, revision=revision,
                                                 torch_dtype=torch.float16).cuda().eval()
    n = args.prompt_tokens
    repeats = 1 + n // max(1, len(tokenizer(PROMPT).input_ids))
    prompt = tokenizer(PROMPT * (repeats + 1), return_tensors="pt").input_ids[:, :n].cuda()
    assert prompt.shape == (1, n)
    def run(batch, length, measured=False):
        inputs = prompt.repeat(batch, 1)
        tokens = []
        events = [torch.cuda.Event(enable_timing=True) for _ in range(length)] if measured and args.performance else []
        start = read()
        if tracer and measured:
            tracer.trace_mark(b"start", batch)
        out = model(inputs, use_cache=True)
        token = out.logits[:, -1].argmax(dim=-1, keepdim=True)
        tokens.append(token)
        if events:
            events[0].record()
        first = read()
        if measured and args.kv_cache:
            from kv_cache import cache_snapshot
            prefill_cache = cache_snapshot(out.past_key_values, batch)
        if tracer and measured:
            tracer.trace_mark(b"decode", batch)
        for step in range(length - 1):
            out = model(token, past_key_values=out.past_key_values, use_cache=True)
            token = out.logits[:, -1].argmax(dim=-1, keepdim=True)
            tokens.append(token)
            if events:
                events[step + 1].record()
            if step == 0 and measured and args.step_boundary:
                torch.cuda.synchronize()
                if tracer:
                    tracer.trace_mark(b"step_end", batch)
        end = read()
        if tracer and measured:
            tracer.trace_mark(b"end", batch)
        ids = torch.cat(tokens, dim=1).cpu()
        assert ids.shape == (batch, length) and torch.equal(ids, ids[:1].expand_as(ids))
        row = dict(batch=batch, start=start, first=first, end=end, ids=ids[0].tolist())
        if measured and args.kv_cache:
            row["kv_cache"] = dict(prefill=prefill_cache, end=cache_snapshot(out.past_key_values, batch))
        if events:
            row["itl_ms"] = [a.elapsed_time(b) for a, b in zip(events, events[1:])]
        return row
    for batch in args.batches:
        run(batch, 16)
    start = read()
    time.sleep(args.idle_seconds)
    idle = [start, read()]
    if args.trace_library:
        tracer = C.CDLL(str(args.trace_library.resolve()))
        tracer.trace_open.argtypes = [C.c_char_p]
        tracer.trace_mark.argtypes = [C.c_char_p, C.c_int]
        tracer.trace_open(str(args.trace_output).encode())
    rows = []
    monitoring = nullcontext()
    if args.performance:
        from inference_metrics import sample_device
        monitoring = sample_device(args.sample_ms)
    with monitoring as samples:
        for repeat in range(args.repeats):
            order = args.batches if repeat % 2 == 0 else reversed(args.batches)
            for batch in order:
                rows.append(dict(run(batch, args.output_tokens, measured=True), repeat=repeat + 1))
    result = dict(model=args.model, revision=revision,
                  protocol=dict(prompt_tokens=n, output_tokens=args.output_tokens, batches=args.batches, repeats=args.repeats, idle_seconds=args.idle_seconds), gpu=torch.cuda.get_device_name(0),
                  torch=torch.__version__, cuda=torch.version.cuda, transformers=transformers.__version__,
                  prompt_ids=prompt[0].tolist(), dtype="float16", idle=idle, runs=rows)
    if tracer:
        tracer.trace_close()
    if args.performance:
        result["samples"] = samples.pop("samples")
        result["health_window"] = samples
        result["protocol"]["sample_ms"] = args.sample_ms
    if args.step_boundary:
        result["protocol"]["step_boundary"] = True
    if args.output:
        with args.output.open("x") as stream:
            json.dump(result, stream, separators=(",", ":"))
        return
    print("TOKEN_EVIDENCE " + json.dumps(result, separators=(",", ":")), flush=True)


if __name__ == "__main__":
    main()
