# A40 inference latency, device activity and placement

Runpod assigned the single A40 to **CA-MTL-1**, catalog region **NORTH_AMERICA**. The acquisition log supplied the pod ID and SHA-256. Both were checked against the provider metadata and downloaded packet before termination. [Placement record](placement.json) · [Raw evidence](evidence.json) · [Replayed distributions](performance.json)

Qwen2.5-0.5B FP16 ran at benchmark commit `4221f3a` with a 128-token prompt, 256 generated tokens per sequence, two repeats at each batch size and 200 ms polling. Each batch size supplied 510 adjacent GPU token intervals. Model TTFT excludes queuing, tokenization and network delivery.

| Batch | Aggregate output tokens/s | Mean TTFT ms | p95 inter-token ms | Mean GPU active % | Mean memory active % | Mean VRAM used % | Mean PCIe TX KB/s | Mean PCIe RX KB/s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 53.71 | 28.74 | 22.80 | 27.97 | 11.50 | 5.07 | 18,158 | 94,639 |
| 8 | 400.59 | 29.62 | 28.08 | 31.21 | 13.76 | 5.06 | 17,178 | 88,241 |

Utilization and PCIe figures average device polls wholly within each request. Device sampling windows can overlap. PCIe measures traffic at the device interface. HBM bandwidth requires separate counters. The single placement and two repeats establish that collection works and give a workload-specific baseline.

Replay with `python results/inference_performance.py results/a40-inference-performance-2026-12-02/evidence.json` from the repository root. For future acquisitions, preserve the pod API response and matching data-center catalog response during the run. Use `python results/runpod_placement.py POD.json CENTER.json evidence.json --observed-pod-id ID --sha256 DIGEST` to emit the public placement fields.
