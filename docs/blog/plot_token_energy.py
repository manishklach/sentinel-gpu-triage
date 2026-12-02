"""Regenerate both inference-energy figures from the SHA-checked trial packets."""
import hashlib
import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parents[1] / "results"
sys.path.insert(0, str(RESULTS))
from summarize_token_energy import summarize

colors = {"H200": "#12645e", "B300": "#ae4925"}
rows = {}
for gpu in colors:
    directory = RESULTS / "h200-b300-token-energy-2026-12-02" / gpu.lower()
    raw = (directory / "evidence.json").read_bytes()
    saved = json.loads((directory / "summary.json").read_bytes())
    digest = saved.pop("sha256")
    replay = summarize(json.loads(raw))
    if hashlib.sha256(raw).hexdigest() != digest or saved != replay:
        raise ValueError(f"{gpu} evidence and summary disagree")
    rows[gpu] = [r for r in replay["windows"] if r["phase"] == "request"]

plt.rcParams.update({"figure.facecolor": "#faf8f3", "axes.facecolor": "#faf8f3",
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.spines.left": False, "font.size": 11})
fig, axes = plt.subplots(1, 3, figsize=(12, 4.3), layout="constrained")
for ax, (metric, unit, fmt) in zip(axes, [
    ("tokens_s", "Output tokens / second", ".0f"),
    ("mean_W", "Mean GPU watts", ".0f"),
    ("J_per_output_token", "GPU joules / output token", ".3f")]):
    for index, (gpu, data) in enumerate(rows.items()):
        xs = [i + (index - .5) * .38 for i in range(2)]
        bars = ax.bar(xs, [r[metric] for r in data], .35, label=gpu, color=colors[gpu])
        ax.bar_label(bars, labels=[format(r[metric], fmt) for r in data], padding=3)
    ax.set(xticks=[0, 1], xticklabels=["Batch 1", "Batch 8"], title=unit)
    ax.margins(y=.2)
axes[0].legend(frameon=False)
fig.suptitle("Qwen2.5-0.5B   /   Full request, four repeats pooled", fontsize=16)
fig.savefig(HERE / "token-energy-comparison.png", dpi=160)
plt.close(fig)

fig, axes = plt.subplots(1, 2, figsize=(9, 4), layout="constrained")
for i, ax in enumerate(axes):
    for gpu, data in rows.items():
        ax.plot(range(1, 5), data[i]["repeat_J_per_token"], marker="o", label=gpu, color=colors[gpu])
    ax.set(title=f"Batch {data[i]['batch']}", xlabel="Repeat", xticks=range(1, 5), ylabel="GPU J / output token")
    ax.set_ylim(bottom=0)
    ax.grid(axis="y", alpha=.18)
axes[0].legend(frameon=False)
fig.suptitle("Run-to-run energy cost   /   Independent vertical scales", fontsize=15)
fig.savefig(HERE / "token-energy-repeats.png", dpi=160)
