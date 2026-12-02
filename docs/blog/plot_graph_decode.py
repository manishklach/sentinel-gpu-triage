"""Plot verified timing and energy measurements from the H200 graph trial."""
from pathlib import Path
import sys
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "results"))
from verify_graph_decode import verify


def main():
    data = verify(ROOT / "results/h200-graph-decode-2026-12-02")
    fig, axes = plt.subplots(2, 2, figsize=(8, 6), layout="constrained")
    metrics = [("between_kernel_gaps_us", "Gaps within traced kernel span", "ms", .001),
               ("itl_p95_ms", "Untraced p95 inter-token latency", "ms", 1),
               ("tokens_s", "Untraced decode throughput", "tokens/s", 1),
               ("J_token", "Untraced gross GPU energy", "J/token", 1)]
    for ax, (key, title, unit, factor) in zip(axes.flat, metrics):
        values = [data[mode][key] * factor for mode in ("eager", "graph")]
        bars = ax.bar(["Eager", "Graph replay"], values, color=["#207470", "#985118"])
        ax.bar_label(bars, fmt="%.2f", padding=3)
        ax.set(title=title, ylabel=unit, ylim=(0, max(values)*1.22))
        ax.spines[["right", "top"]].set_visible(False)
    fig.suptitle("H200  /  Qwen2.5-0.5B  /  batch 1", fontweight="bold")
    fig.savefig(Path(__file__).with_name("h200-graph-decode.png"), dpi=160)


if __name__ == "__main__":
    main()
