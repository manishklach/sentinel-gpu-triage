"""Measure gross single-GPU energy during fixed-length greedy generation."""
import ctypes as C
import json
import time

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
    if torch.cuda.device_count() != 1:
        raise ValueError("One exclusively allocated GPU is required")
    torch.manual_seed(0)
    read = counter()
    tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=REVISION)
    model = AutoModelForCausalLM.from_pretrained(MODEL, revision=REVISION,
                                                 torch_dtype=torch.float16).cuda().eval()
    prompt = tokenizer(PROMPT * 12, return_tensors="pt").input_ids[:, :128].cuda()
    assert prompt.shape == (1, 128)
    def run(batch, length):
        inputs = prompt.repeat(batch, 1)
        tokens = []
        start = read()
        out = model(inputs, use_cache=True)
        token = out.logits[:, -1].argmax(dim=-1, keepdim=True)
        tokens.append(token)
        first = read()
        for _ in range(length - 1):
            out = model(token, past_key_values=out.past_key_values, use_cache=True)
            token = out.logits[:, -1].argmax(dim=-1, keepdim=True)
            tokens.append(token)
        end = read()
        ids = torch.cat(tokens, dim=1).cpu()
        assert ids.shape == (batch, length) and torch.equal(ids, ids[:1].expand_as(ids))
        return dict(batch=batch, start=start, first=first, end=end, ids=ids[0].tolist())
    for batch in (1, 8):
        run(batch, 16)
    start = read()
    time.sleep(5)
    idle = [start, read()]
    rows = [run(b, OUTPUT) for b in (1, 8, 8, 1)]
    result = dict(model=MODEL, revision=REVISION, gpu=torch.cuda.get_device_name(0),
                  torch=torch.__version__, cuda=torch.version.cuda, transformers=transformers.__version__,
                  prompt_ids=prompt[0].tolist(), dtype="float16", idle=idle, runs=rows)
    print("TOKEN_EVIDENCE " + json.dumps(result, separators=(",", ":")), flush=True)


if __name__ == "__main__":
    main()
