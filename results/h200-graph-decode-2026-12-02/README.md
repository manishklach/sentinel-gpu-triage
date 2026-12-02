# H200 eager versus CUDA Graph decode

One Runpod H200, batch 1, FP16 Qwen2.5-0.5B with a fixed 128-token prompt, static KV cache and 128 measured decode steps per window. Both paths used the same software and generated identical token IDs. Four untraced windows per mode provide the latency, throughput and energy measurements. A separate profiler pass covers one step per mode. [Results, figure and interpretation](../../docs/blog/is-decode-waiting.md)

From the repository root, run `python results/verify_graph_decode.py results/h200-graph-decode-2026-12-02` to check the acquisition hashes, output equivalence, trial ordering, energy and time deltas, and trace contents. Run `python docs/blog/plot_graph_decode.py` to regenerate the figure with Matplotlib.

- `runs.json` records the GPU, Runpod pod ID, model revision, prompt IDs, PyTorch/CUDA versions, trial order, token IDs, individual CUDA-event intervals and bounding NVML energy-counter reads.
- `eager.json.gz` and `graph.json.gz` contain the compressed Chrome traces from PyTorch's CPU/CUDA profiler. Open a decompressed trace in a compatible trace viewer to inspect host submissions and device kernels.
- `SHA256SUMS` was generated on the pod and verified against the downloaded files before deletion.

To repeat on a single H200 with the same stack, use PyTorch 2.9.1+cu130, Transformers 4.46.3 and the pinned model in the script. Supply the allocation ID via `RUNPOD_POD_ID` if the SSH shell lacks it. Run `python examples/graph_decode.py NEW_DIRECTORY`, then generate the inventory inside the new directory with `sha256sum runs.json eager.json.gz graph.json.gz > SHA256SUMS`.

The initial attempt ended before serialization because the SSH environment omitted the pod ID. A subsequent capture lacked eager CUDA activity and failed verification. The published complete run used an extra profiler warm-up and repeated both modes on the same allocation. The rejected data contribute no measurements to the comparison.

Runpod recorded creation at 19:35:57 UTC on 2026-12-02. Deletion returned HTTP 204 and read-back returned 404 by 19:40:44 UTC. At the quoted $5.29/hour, elapsed compute for all attempts was approximately $0.42.
