# A100 energy per generated token

A single NVIDIA A100-SXM4-80GB ran Qwen2.5-0.5B at revision `060db6499f32faf8b98477b0a26969ef7d8b9987`, using FP16, Transformers 4.46.3, PyTorch 2.4.1+cu124 and CUDA 12.4. Each sequence used the same 128-token prompt and generated 256 tokens with greedy cached decoding and fixed length, including any tokens after EOS. Both batch sizes were warmed before measuring. The measured order was 1, 8, 8, 1. The loaded-model idle reference was 84.2 W over 5.00 seconds.

| Batch | Window | Total generated tokens across two runs | Pooled tokens/s | Mean GPU W | Gross GPU J/token |
|---:|---|---:|---:|---:|---:|
| 1 | decode | 510 | 53.81 | 92.49 | 1.7190 |
| 1 | request | 512 | 53.75 | 92.04 | 1.7123 |
| 8 | decode | 4080 | 421.66 | 97.03 | 0.2301 |
| 8 | request | 4096 | 421.19 | 97.60 | 0.2317 |

Decode starts after prompt processing and selection of the first output token. Its denominator is 255 further tokens per sequence. Request includes prompt processing and all 256 generated tokens per sequence. The numerator is the change in cumulative device energy from NVML, converted from mJ to J. Mean power divides that change by elapsed time. Measurements cover GPU energy during the synchronized model window, including baseline device draw. They exclude model loading, tokenization, CPU energy and serving infrastructure. Aggregate batch throughput counts every sequence; single-user latency and output quality are separate measurements. Two repeats on a single placement are a pilot.

[Raw counter boundaries, times and token IDs](evidence.json) · [Benchmark source](../../token_energy.py)
