# Longer single-GPU inference energy trials

Each GPU ran the pinned Qwen2.5-0.5B checkpoint in FP16 with a 128-token prompt. Each sequence generated 512 tokens using greedy cached decoding. Four repetitions at each batch size produced 18,432 output tokens per GPU. The A100 pilot used 256 tokens and two repetitions. Each GPU represents one placement.

| GPU | Batch | Window | Counted output tokens | GPU J | Mean W | Tokens/s | J/output token | Repeat range (J/token) |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| NVIDIA H200 | 1 | decode | 2,044 | 2,916.79 | 135.76 | 95.13 | 1.4270 | 1.4106–1.4360 |
| NVIDIA H200 | 1 | request | 2,048 | 2,916.79 | 135.36 | 95.04 | 1.4242 | 1.4079–1.4332 |
| NVIDIA H200 | 8 | decode | 16,352 | 3,451.64 | 146.64 | 694.72 | 0.2111 | 0.2104–0.2120 |
| NVIDIA H200 | 8 | request | 16,384 | 3,451.64 | 146.24 | 694.15 | 0.2107 | 0.2100–0.2116 |

Request includes the prompt forward pass and counts all generated tokens. Decode begins once the first output token per sequence is available. Rows pool joules, time and tokens before division. Mean watts equal GPU joules divided by elapsed seconds. J/token includes idle draw during the measured window and excludes CPU, network and facility power. The idle reference was measured after model warmup.

- NVIDIA H200 measured 115.11 W during the idle window. PyTorch 2.4.1+cu124, CUDA 12.4, Transformers 4.46.3. [Raw evidence](h200/evidence.json) · [Verified summary](h200/summary.json)

Replay either summary with `python results/summarize_token_energy.py path/to/evidence.json --sha256 EXPECTED_DIGEST` from the repository root. Each summary records the SHA-256 checked against the acquisition host. Raw evidence contains synchronized boundaries and prompt and generated IDs. Short prefill intervals can show no counter advance and cannot resolve prefill power reliably.

## B300 acquisition

The single B300 SXM6 pod was provisioned at $10.49/hour. Its last observed logs showed the CUDA image downloading. The budget watchdog terminated the pod, and Runpod subsequently returned HTTP 404 for its ID. No B300 evidence was recovered. The table therefore contains only H200 measurements.
