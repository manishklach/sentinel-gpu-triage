# Two H200s, one prompt, and a 40-token/s gap

The H200 in US-GA-2 produced 728.21 output tokens/s. Its counterpart in US-NC-1 produced 688.10. Georgia finished the same work faster, yet consumed slightly more energy per output token. A third number explains how both observations fit together: mean GPU power during the requests rose from 143.36 W to 153.64 W. Dividing watts by tokens/s gives 0.2083 and 0.2110 J/token respectively. [Verified comparison](../../results/h200-lottery-pilot-2026-12-02/comparison.md)

## What went into one measurement

Each physically distinct H200 ran Qwen2.5-0.5B in FP16 with the same model revision, container image, PyTorch 2.9.1 and CUDA 13.0. Each sequence had a fixed 128-token prompt and 512 generated tokens. Eight repeats at each of batches 1 and 8 yielded 36,864 output tokens per GPU. The headline pools batch 8, repeats 2–8: 28,672 output tokens per allocation. We divide total GPU energy and total tokens by their appropriate pooled denominators. Request energy includes prefill and the GPU power floor. Loaded-model idle, sampled separately, was 117.90 W in North Carolina and 125.82 W in Georgia. [North Carolina card](../../results/h200-lottery-pilot-2026-12-02/gpu-a/card.md) · [Georgia card](../../results/h200-lottery-pilot-2026-12-02/gpu-b/card.md)

![Batch 8 throughput and gross energy for repeat 1, repeats 2–8 and all eight on both H200s](h200-pilot-energy.png)

Repeat 1 matters. Both allocations initially delivered under 196 tokens/s and consumed over 0.64 J/token. Including that request moves throughput to 520.84 and 543.21 tokens/s across all eight. The later seven repeats were the prespecified comparison window. The measurements establish the first-repeat penalty without isolating its cause.

## Where the latency changed

![Batch 8 mean model time to first token and p95 inter-token interval across the three repeat windows](h200-pilot-latency.png)

For repeats 2–8, mean model-side time to first token was 18.34 ms in North Carolina and 17.80 ms in Georgia. The p95 interval between successive token-ready steps was 11.74 and 11.23 ms. Each batch produces eight tokens per decode step, so each repeat contributes 511 adjacent intervals, counted once per step. Repeat 1 alone supplied enough slow steps to lift the all-eight p95 above 42 ms on both GPUs. These timings cover model execution and exclude client transport and queueing.

The separate 32-launch C diagnostic measured median kernel times of 9.600 and 9.760 microseconds, respectively. Both final known-answer readbacks passed. The GPU with higher inference throughput had the slightly longer diagnostic median. Each benchmark exercises a different workload. One visit per GPU also leaves hardware, host and placement effects entangled. [C timings for North Carolina](../../results/h200-lottery-pilot-2026-12-02/gpu-a/native/kernel.ndjson) · [C timings for Georgia](../../results/h200-lottery-pilot-2026-12-02/gpu-b/native/kernel.ndjson)

## How a completed phase survives pod deletion

The first two rentals waited for a single final archive. The budget deadline deleted both pods before that archive reached the workstation. Their exclusion records remain public. For the retry, each finished phase could reach the workstation while the next measurement was running. [First attempt records](../../results/h200-lottery-pilot-2026-12-02/attempts.json)

1. **Seal the phase on the pod.** The collector archives closed output files in a temporary gzip tar file. An atomic rename makes the complete archive visible to the sender.
2. **Verify it off-pod.** The SSH sender emits the phase name, compressed byte length and SHA-256, followed by the bytes. The workstation checks both length and digest, flushes the file to disk and atomically renames it into its local phase directory.
3. **Recover after interruption.** A fresh stream replays the available archives. The receiver accepts byte-identical duplicates and rejects conflicting or truncated frames. A lost connection therefore leaves earlier verified phases available for inspection. Loss of the pod can still cost the phase in progress or a completed archive that has yet to arrive.
4. **Admit a complete card.** The final phase supplies the inventory. Restore checks the complete file set and hashes, and the card verifier independently replays 54 reported cells per GPU. Only then were the pods deleted. The two earlier exclusions still count as failed acquisitions.

The retry used approximately $1.18 of compute at the quoted rate. Both deletions were confirmed by provider read-back. To reproduce the figures, run `python docs/blog/plot_h200_pilot.py` from the repository root after verifying the registry. [Acquisition and replay guide](../acquisition-and-replay.md) · [Registry](../registry/README.md)

## What batching changed on each H200

The same seven-repeat window lets us compare batches within each allocation. North Carolina went from 86.30 to 688.10 output tokens/s when batch size rose from one to eight. Georgia went from 91.28 to 728.21. Both gains were about 7.97×, while gross energy per output token fell from 1.5433 to 0.2083 J in North Carolina and from 1.5570 to 0.2110 J in Georgia. The additional sequences shared a decode step. In Georgia, for example, the p95 interval between steps was 11.21 ms at batch 1 and 11.23 ms at batch 8.

Batching also has a memory cost. In the separate cache trial, both allocations recorded 12,288 logical bytes per cached token. A 128-token prompt therefore occupied 1.5 MiB at batch 1 and 12 MiB at batch 8. By the final observed step the batch-8 payload reached 23.906 MiB on each GPU. These are tensor payload sizes for the shorter cache workload. Estimating serving capacity would additionally require allocator overhead, other model allocations and a workload representative of the service. [North Carolina cache evidence](../../results/h200-lottery-pilot-2026-12-02/gpu-a/kv-health.json) · [Georgia cache evidence](../../results/h200-lottery-pilot-2026-12-02/gpu-b/kv-health.json)
