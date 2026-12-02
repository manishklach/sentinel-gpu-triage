"""Check both benchmark packets and print the within-device model comparison."""
import json
from pathlib import Path
import sys

from verify_graph_decode import verify


def compare(root):
    reference = None
    comparisons = {}
    for size, revision in [("0.5B", "060db6499f32faf8b98477b0a26969ef7d8b9987"),
                           ("7B", "d149729398750b98c0af14eb82c78cfe92750796")]:
        folder = root / size
        summary = verify(folder)
        data = json.loads((folder / "runs.json").read_bytes())
        if data["model"] != f"Qwen/Qwen2.5-{size}" or data["revision"] != revision:
            raise ValueError(f"Unexpected checkpoint for {size}")
        identity = [data[k] for k in ("pod", "device_hash", "torch", "cuda", "prompt")]
        if reference is not None and reference != identity:
            raise ValueError("Pod, device, stack or prompt mismatch")
        reference = identity
        eager, graph = summary["eager"], summary["graph"]
        comparisons[size] = dict(**summary,
            mean_ms_saved=1000/eager["tokens_s"]-1000/graph["tokens_s"],
            p95_ms_saved=eager["itl_p95_ms"]-graph["itl_p95_ms"],
            speedup=graph["tokens_s"]/eager["tokens_s"],
            energy_reduction_pct=100*(1-graph["J_token"]/eager["J_token"]))
    return comparisons


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1])), indent=2))
