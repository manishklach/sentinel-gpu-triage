"""Render the paired model-size results from the verified raw packets."""
from pathlib import Path
import sys

import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "results"))
from compare_graph_models import compare


def main():
    comparison = compare(ROOT / "results/h200-graph-model-size-2026-12-02")
    fig, axes = plt.subplots(2, 2, figsize=(9, 6.5), layout="constrained")
    for ax, (key, title, unit) in zip(axes.flat, [
        ("tokens_s", "Decode throughput", "tokens/s"),
        ("J_token", "Gross decode energy", "J/token"),
        ("itl_p95_ms", "p95 inter-token latency", "ms"),
        ("between_kernel_gaps_us", "Between-kernel gaps in one traced step", "ms"),
    ]):
        for i, (mode, color) in enumerate([("eager", "#207470"), ("graph", "#985118")]):
            values = [packet[mode][key] for packet in comparison.values()]
            if key == "between_kernel_gaps_us":
                values = [v/1000 for v in values]
            bars = ax.bar([v+(i-.5)*.36 for v in range(2)], values, width=.35,
                          label=mode.capitalize(), color=color)
            ax.bar_label(bars, fmt="%.2f", padding=2, fontsize=8)
        ax.set(title=title, ylabel=unit, xticks=[0,1], xticklabels=list(comparison))
        ax.margins(y=.22)
        ax.spines[["top", "right"]].set_visible(False)
    handles, labels = axes.flat[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside lower center", ncol=2, frameon=False)
    fig.suptitle("Qwen2.5 on one H200  /  batch-one FP16 decode", fontweight="bold")
    fig.savefig(Path(__file__).with_name("h200-graph-model-size.png"), dpi=160)


if __name__ == "__main__":
    main()
