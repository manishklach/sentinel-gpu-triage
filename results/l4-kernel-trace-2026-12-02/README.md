# Inside one decode step on NVIDIA L4

The seven-launch integer canary returned 7 in all 1,024 lanes, and CUPTI recorded exactly seven kernels. Both the canary and the Qwen inference trace reported zero dropped records. The GPU ran CUDA 12.4 with PyTorch 2.4.1, Transformers 4.46.3 and a pinned FP16 Qwen2.5-0.5B checkpoint.

![First decode step aligned by CUDA stream at batches 1 and 8](decode-step.png)

| First decode step | GPU kernel launches | Elapsed ms | Kernel or copy coverage | Median kernel µs | 95th percentile µs |
|---|---:|---:|---:|---:|---:|
| Batch 1 | 1,029 | 26.61 | 23.29% | 2.14 | 37.70 |
| Batch 8 | 1,053 | 23.50 | 30.61% | 2.37 | 38.24 |

One decode step generated one token per sequence. The eight-sequence step issued 24 additional launches. Its shorter elapsed time is a single observation per batch. Repeated, counterbalanced runs would be needed to distinguish a batching effect from run variation. CUPTI recorded no memory-copy activities within either step. Coverage merges the recorded activity intervals across streams. Uncovered time can include host dispatch, synchronization, tracing overhead or unobserved GPU activity. This packet cannot determine which caused a particular gap. Launch dimensions, registers per thread and shared memory describe resource allocation. Achieved occupancy, Tensor Core activity and DRAM bandwidth require a separate counter pass.

## Paired timing

Both runs warmed the model and used the same 128-token prompt, 16 output tokens per sequence, batches 1 and 8, and a synchronization after the first decode step. Prompt and generated IDs matched. Each configuration ran once on the same pod, control first. Traced full requests took 387.07 vs 322.22 ms at batch 1 (+20.1%) and 373.69 vs 348.39 ms at batch 8 (+7.3%). These single paired differences include run variation. Use the earlier longer untraced trials for inference energy comparisons.

## Reproduce

On the tested Linux CUDA 12.4 layout, build with `make kernel-trace CUPTI_HOME=/usr/local/cuda`. The collector uses the CUPTI Kernel9 and Memcpy5 packet layouts. From the repository root:

```sh
python examples/trace_canary.py ./build/libkernel_trace.so canary.tsv
opts="--output-tokens 16 --batches 1 8 --repeats 1 --idle-seconds 5 --step-boundary"
python token_energy.py $opts --output control.json
python token_energy.py $opts --output traced.json --trace-library build/libkernel_trace.so --trace-output trace.tsv
python results/replay_kernel_trace.py trace.tsv
```

For offline replay, run `sha256sum -c SHA256SUMS` inside this results directory, then run `python ../replay_kernel_trace.py trace.tsv.gz`. The raw TSV records kernel start/end (ns), device, stream, correlation ID, grid/block dimensions, registers per thread, static/dynamic shared bytes and kernel name. Copy rows contain bytes and CUPTI copy-kind ID. Marker rows delimit synchronized windows using the CUPTI clock. The [summary](summary.json) includes accumulated kernel duration by name and uncovered time. The [plot script](plot.py) rebuilds the timeline from the packet.
