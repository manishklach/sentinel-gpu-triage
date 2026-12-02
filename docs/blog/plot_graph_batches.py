"""Draw the same-H200 batch comparison from the four verified packets."""
from pathlib import Path
import sys

import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent
RESULTS = OUT.parents[1] / "results"
sys.path.insert(0, str(RESULTS))
from compare_graph_models import compare


def figure(name, metrics, configs):
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2), layout="constrained")
    for ax, (key, title, unit, divisor, fmt) in zip(axes, metrics):
        for i, (mode, color) in enumerate([("eager", "#176963"), ("graph", "#98451a")]):
            values = [config[mode][key] / divisor for config in configs]
            bars = ax.bar([j + (i-.5)*.4 for j in range(4)], values, .38,
                          color=color, label=["Eager", "Graph replay"][i])
            ax.bar_label(bars, fmt=fmt, fontsize=8, padding=2)
        ax.set(title=title, ylabel=unit, xticks=range(4),
               xticklabels=["0.5B\nbatch 1", "0.5B\nbatch 8", "7B\nbatch 1", "7B\nbatch 8"])
        ax.spines[["top", "right"]].set_visible(False)
        ax.margins(y=.20)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside lower center", ncol=2, frameon=False)
    fig.savefig(OUT / name, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    root = RESULTS / "h200-graph-batches-2026-12-02"
    batches = {b: compare(root / f"batch-{b}") for b in (1, 8)}
    configs = [batches[b][m] for m in ("0.5B", "7B") for b in (1, 8)]
    figure("h200-batch-energy.png", [
        ("tokens_s", "Aggregate decode throughput", "output tokens/s", 1, "%.1f"),
        ("J_token", "Gross GPU energy per output token", "J/token", 1, "%.3f")], configs)
    figure("h200-batch-latency.png", [
        ("between_kernel_gaps_us", "Between-kernel gaps in one profiled step", "ms", 1000, "%.2f"),
        ("itl_p95_ms", "Untraced p95 inter-token interval", "ms", 1, "%.2f")], configs)
