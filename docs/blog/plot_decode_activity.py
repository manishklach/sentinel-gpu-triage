"""Rebuild the three H200 activity panels from the archived decode packets."""
from pathlib import Path
import sys

import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parents[1] / "results"
sys.path.insert(0, str(RESULTS))
from verify_decode_activity import measurements


def main():
    rows = list(measurements(RESULTS / "h200-decode-activity-2026-12-02"))
    fig, axes = plt.subplots(3, 1, figsize=(8, 8), layout="constrained")
    for ax, index, title, unit in zip(axes, (3, 4, 5),
            ("Streaming multiprocessors busy", "HBM bandwidth utilization",
             "Summed gaps within one traced decode step"), ("%", "% of theoretical peak", "ms")):
        for i, (mode, color) in enumerate([("eager", "#176963"), ("graph", "#98451a")]):
            data = [row[index] for row in rows if row[2] == mode]
            bars = ax.bar([x+(i-.5)*.38 for x in range(4)], data, .36, color=color,
                          label=("Eager", "CUDA Graph replay")[i])
            ax.bar_label(bars, fmt="%.2f", padding=2, fontsize=9)
        ax.set(title=title, ylabel=unit, xticks=range(4),
               xticklabels=["0.5B / batch 1", "0.5B / batch 8", "7B / batch 1", "7B / batch 8"])
        ax.margins(y=.24)
        ax.spines[["top","right"]].set_visible(False)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside lower center", ncol=2, frameon=False)
    fig.savefig(HERE / "h200-decode-activity.png", dpi=160)


if __name__ == "__main__":
    main()
