"""Render the pilot figures directly from both verified allocation cards."""
import json
from pathlib import Path

import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent
SOURCE = OUT.parents[1] / "results/h200-lottery-pilot-2026-12-02"
WINDOWS = ["Repeat 1", "Repeats 2\u20138", "All 8"]
DEVICES = [("a", "US-NC-1", "#116466"), ("b", "US-GA-2", "#994315")]


def figure(name, metrics):
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), layout="constrained")
    for ax, (metric, title, unit, digits) in zip(axes, metrics):
        for i, (device, label, color) in enumerate(DEVICES):
            card = json.loads((SOURCE / f"gpu-{device}/card.json").read_bytes())
            values = [card["batches"]["8"][window][metric] for window in WINDOWS]
            bars = ax.bar([x + (i - 0.5) * 0.38 for x in range(3)], values,
                          width=0.36, color=color, label=label)
            ax.bar_label(bars, fmt=f"%.{digits}f", fontsize=8, padding=3)
        ax.set(title=title, ylabel=unit, xticks=range(3), xticklabels=WINDOWS)
        ax.margins(y=0.17)
        ax.spines[["top", "right"]].set_visible(False)
        ax.legend(frameon=False, fontsize=8)
    fig.suptitle("Two H200 allocations  /  batch 8", fontweight="bold")
    fig.savefig(OUT / name, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    figure("h200-pilot-energy.png", [
        ("tokens_s", "Output throughput", "tokens/s", 1),
        ("request_j_token", "Gross GPU energy per output token", "J/token", 3)])
    figure("h200-pilot-latency.png", [
        ("ttft_ms", "Mean model time to first token", "ms", 2),
        ("itl_p95_ms", "95th percentile inter-token interval", "ms", 2)])
