# Does CUDA Graph replay save as much time on a larger Qwen model?

One single-GPU Runpod allocation in US-NC-1 ran Qwen2.5-0.5B first and Qwen2.5-7B second. Each model ran eager and graph replay in the same process. The two processes recorded the same device UUID digest, pod ID, software versions and prompt token IDs. The model-size comparison uses this allocation for both models. The earlier standalone 0.5B experiment is archived separately.

| Fixed across both models | Setting |
|---|---|
| Software | PyTorch 2.9.1+cu130, CUDA 13.0, Transformers 4.46.3 |
| Inputs | Identical 128-token prompt, batch 1, FP16, greedy decode |
| Attention and cache | SDPA, explicit mask, fixed-size KV cache |
| Timing window | 128 additional tokens after prefill per repeat, four repeats per mode |
| Order within each model | Eager, graph, graph, eager, repeated twice |
| Energy | Gross GPU energy from synchronized NVML counter reads |
| Device tracing | One separate step per mode after profiler warm-up |

## Replay the evidence

Run these commands from the repository root. The verifier checks both on-pod SHA-256 inventories, replays each model's measurements, checks greedy token equivalence within each model and compares the allocation identity and prompt across models. Throughput and energy pool the untraced windows before division. Mean milliseconds saved per token is the eager minus graph difference in pooled elapsed time per token. The p95 difference uses CUDA-event intervals, excluding each window's first interval.

~~~sh
python results/compare_graph_models.py results/h200-graph-model-size-2026-12-02
python docs/blog/plot_graph_model_size.py
~~~

Each packet contains raw energy/timing windows, every output token ID, CUDA-event intervals and both compressed profiler timelines. The launched kernels, their durations and their start times can be inspected independently in the Chrome trace files. The summed gap counts time inside the first-to-last kernel span with no recorded kernel executing. Tracing itself affects that time. [0.5B packet](0.5B/) · [7B packet](7B/) · [Technical blog and figure](../../docs/blog/is-decode-waiting.md#does-the-speedup-survive-at-7b)

To repeat the acquisition, use a fresh output directory for each invocation of `python examples/graph_decode.py OUTPUT --size 0.5B` or `--size 7B` on the same single-H200 pod. Export the assigned `RUNPOD_POD_ID` into both processes. The script pins both model revisions. Inside each output directory run `sha256sum runs.json eager.json.gz graph.json.gz > SHA256SUMS`, then copy and replay each packet off-pod.

## Allocation cost and cleanup

The pod was created at 19:43:17 UTC on 2026-12-02. Both model bundles passed verification off-pod before deletion. Runpod returned 204 for deletion and 404 for the subsequent lookup by 19:46:05 UTC. Estimated compute for the entire allocation at $5.29/hour was $0.25.
