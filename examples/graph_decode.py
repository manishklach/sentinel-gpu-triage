"""Paired fixed-batch eager and captured decode on a single H200."""
import argparse
import hashlib
import gzip
import json
import os
from pathlib import Path
import sys
import tempfile

import torch
from transformers import StaticCache

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from token_energy import AutoModelForCausalLM, AutoTokenizer, MODEL, PROMPT, REVISION, counter

N = 128
STEPS = 128


@torch.inference_mode()
def main(dest, model_id=MODEL, revision=REVISION, batch=1, activity=False):
    dest.mkdir()
    gpu = torch.cuda.get_device_name()
    assert torch.cuda.device_count() == 1 and gpu == "NVIDIA H200"
    read = counter()
    tokenizer = AutoTokenizer.from_pretrained(model_id, revision=revision)
    prompt = tokenizer(PROMPT * 20, return_tensors="pt").input_ids[:, :N].repeat(batch, 1).cuda()
    model = AutoModelForCausalLM.from_pretrained(model_id, revision=revision,
        torch_dtype=torch.float16, attn_implementation="sdpa").cuda().eval()
    cache = StaticCache(model.config, batch_size=batch, max_cache_len=N+STEPS,
                        device="cuda", dtype=torch.float16)
    token = torch.zeros((batch, 1), device="cuda", dtype=torch.long)
    pos = torch.zeros(1, device="cuda", dtype=torch.long)
    keys = torch.arange(N+STEPS, device="cuda")
    prompt_pos = keys[:N]

    def reset():
        cache.reset()
        logits = model(prompt, past_key_values=cache, cache_position=prompt_pos).logits
        token.copy_(logits[:, -1].argmax(-1, keepdim=True))
        pos.fill_(N)

    def step():
        mask = (keys > pos).to(torch.float16).reshape(1, 1, 1, -1) * -65504
        out = model(token, past_key_values=cache, cache_position=pos,
                    position_ids=pos.view(1, 1), attention_mask=mask)
        token.copy_(out.logits[:, -1].argmax(-1, keepdim=True))
        pos.add_(1)

    reset()
    side = torch.cuda.Stream()
    side.wait_stream(torch.cuda.current_stream())
    with torch.cuda.stream(side):
        for _ in range(3):
            step()
    torch.cuda.current_stream().wait_stream(side)
    graph = torch.cuda.CUDAGraph()
    with torch.cuda.graph(graph):
        step()

    monitor = None
    if activity:
        from decode_activity import ActivityWindow
        monitor = ActivityWindow()
    rows = []
    for mode in ["eager", "graph", "graph", "eager"] * 2:
        reset()
        history = torch.empty((STEPS, batch), device="cuda", dtype=torch.long)
        events = [torch.cuda.Event(enable_timing=True) for _ in range(STEPS+1)]
        for event in events:
            event.record()
        if monitor:
            torch.cuda.synchronize()
            monitor.begin()
        start = read()
        events[0].record()
        for i in range(STEPS):
            (step if mode == "eager" else graph.replay)()
            history[i].copy_(token[:, 0])
            events[i+1].record()
        end = read()
        rows.append(dict(mode=mode, start=start, end=end, ids=(history[:, 0] if batch == 1 else history).tolist(),
                         step_ms=[a.elapsed_time(b) for a,b in zip(events, events[1:])]))
        if monitor:
            rows[-1]['activity'] = monitor.finish()
    if monitor:
        monitor.close()
    data = dict(batch=batch, gpu=gpu, pod=os.environ["RUNPOD_POD_ID"], model=model_id, revision=revision,
                device_hash=hashlib.sha256(str(torch.cuda.get_device_properties(0).uuid).encode()).hexdigest(),
                torch=str(torch.__version__), cuda=torch.version.cuda, prompt=prompt.tolist(), rows=rows)
    (dest/"runs.json").write_text(json.dumps(data))
    # Prime Kineto/CUPTI before collecting either measured activity trace.
    reset()
    with torch.profiler.profile(activities=[torch.profiler.ProfilerActivity.CPU,
                                           torch.profiler.ProfilerActivity.CUDA]):
        step()
        torch.cuda.synchronize()
    for mode, func in [("eager",step), ("graph",graph.replay)]:
        reset()
        torch.cuda.synchronize()
        with torch.profiler.profile(activities=[torch.profiler.ProfilerActivity.CPU,
                                               torch.profiler.ProfilerActivity.CUDA]) as prof:
            func()
            torch.cuda.synchronize()
        with tempfile.NamedTemporaryFile(suffix=".json") as tmp:
            prof.export_chrome_trace(tmp.name)
            with gzip.open(dest/(mode+".json.gz"), "wb") as compressed:
                compressed.write(Path(tmp.name).read_bytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--size", choices=["0.5B", "7B"], default="0.5B")
    parser.add_argument('--batch', type=int, choices=[1, 8], default=1)
    parser.add_argument('--activity', action='store_true', help='capture NVML GPM and utilization history')
    args = parser.parse_args()
    models = {"0.5B": (MODEL, REVISION),
              "7B": ("Qwen/Qwen2.5-7B", "d149729398750b98c0af14eb82c78cfe92750796")}
    main(args.output, *models[args.size], batch=args.batch, activity=args.activity)
