"""Replay the four H200 packets and print a same-allocation batch comparison."""
import json
from pathlib import Path
import sys

from compare_graph_models import compare


def report(root):
    reference = None
    lines = ["| Model | Batch | Mode | Output tokens/s | Elapsed ms/output token | "
             "p95 inter-token ms | GPU J/output token | Traced gaps ms/step | Traced kernels |",
             "|---|---:|---|---:|---:|---:|---:|---:|---:|"]
    for batch in (1, 8):
        folder = root / f"batch-{batch}"
        for model, metrics in compare(folder).items():
            run = json.loads((folder / model / "runs.json").read_bytes())
            identity = tuple(run[k] for k in ("pod", "device_hash", "torch", "cuda", "gpu"))
            identity += (tuple(run["prompt"][0]),)
            if run["batch"] != batch or (reference is not None and reference != identity):
                raise ValueError("Batch, device, prompt or software differs from protocol")
            reference = identity
            for mode in ("eager", "graph"):
                m = metrics[mode]
                lines.append(f"| {model} | {batch} | {mode} | {m['tokens_s']:.2f} | "
                             f"{1000/m['tokens_s']:.3f} | {m['itl_p95_ms']:.3f} | "
                             f"{m['J_token']:.4f} | {m['between_kernel_gaps_us']/1000:.3f} | "
                             f"{m['kernels']} |")
    return "\n".join(lines)


if __name__ == "__main__":
    print(report(Path(sys.argv[1])))
