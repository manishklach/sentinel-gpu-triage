# Longer single-GPU inference energy trials

Each GPU ran the pinned Qwen2.5-0.5B checkpoint in FP16 with a 128-token prompt. Each sequence generated 512 tokens using greedy cached decoding. Four repetitions at each batch size produced 18,432 output tokens per GPU. The A100 pilot used 256 tokens and two repetitions. Each GPU represents one placement.

| GPU | Batch | Window | Counted output tokens | GPU J | Mean W | Tokens/s | J/output token | Repeat range (J/token) |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| NVIDIA H200 | 1 | decode | 2,044 | 2,916.79 | 135.76 | 95.13 | 1.4270 | 1.4106–1.4360 |
| NVIDIA H200 | 1 | request | 2,048 | 2,916.79 | 135.36 | 95.04 | 1.4242 | 1.4079–1.4332 |
| NVIDIA H200 | 8 | decode | 16,352 | 3,451.64 | 146.64 | 694.72 | 0.2111 | 0.2104–0.2120 |
| NVIDIA H200 | 8 | request | 16,384 | 3,451.64 | 146.24 | 694.15 | 0.2107 | 0.2100–0.2116 |
| NVIDIA B300 SXM6 AC | 1 | decode | 2,044 | 5,298.89 | 243.94 | 94.10 | 2.5924 | 2.4891–2.8496 |
| NVIDIA B300 SXM6 AC | 1 | request | 2,048 | 5,323.38 | 244.40 | 94.02 | 2.5993 | 2.4875–2.8440 |
| NVIDIA B300 SXM6 AC | 8 | decode | 16,352 | 5,442.65 | 259.53 | 779.74 | 0.3328 | 0.3282–0.3348 |
| NVIDIA B300 SXM6 AC | 8 | request | 16,384 | 5,442.65 | 258.80 | 779.06 | 0.3322 | 0.3276–0.3341 |

Request includes the prompt forward pass and counts all generated tokens. Decode begins once the first output token per sequence is available. Rows pool joules, time and tokens before division. Mean watts equal GPU joules divided by elapsed seconds. J/token includes idle draw during the measured window and excludes CPU, network and facility power. The idle reference was measured after model warmup.

- NVIDIA H200 measured 115.11 W during the idle window. PyTorch 2.4.1+cu124, CUDA 12.4, Transformers 4.46.3. [Raw evidence](h200/evidence.json) · [Verified summary](h200/summary.json)
- NVIDIA B300 SXM6 AC measured 231.43 W during the idle window. PyTorch 2.9.1+cu130, CUDA 13.0, Transformers 4.46.3. [Raw evidence](b300/evidence.json) · [Verified summary](b300/summary.json)

Replay either summary with `python results/summarize_token_energy.py path/to/evidence.json --sha256 EXPECTED_DIGEST` from the repository root. Each summary records the SHA-256 checked against the acquisition host. Raw evidence contains synchronized boundaries and prompt and generated IDs. Short prefill intervals can show no counter advance and cannot resolve prefill power reliably.

At batch 1 the four full-request measurements ranged from 2.4875 to 2.8440 J/token on B300 SXM6 AC and 1.4079 to 1.4332 on H200. The decode-only ranges were 2.4891–2.8496 and 1.4106–1.4360, respectively. Loaded-idle power was about 95% of mean request power on B300 (231.43/244.40 W) and 85% on H200 (115.11/135.36 W). Those ratios compare separately measured windows. Attributing a fraction of request energy to idle would require assuming the idle draw persisted during execution.

The first B300 PC attempt ended during image download. The retry on B300 SXM6 AC completed all eight runs. GPU placements and CUDA/PyTorch versions differ, so the comparison describes these two trials.
