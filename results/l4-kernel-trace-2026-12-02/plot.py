"""Plot the first synchronized decode step, grouped by actual CUDA stream."""
import gzip
import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Patch

root = Path(__file__).resolve().parent
windows = json.loads((root / "summary.json").read_bytes())["phases"]
windows = [w for w in windows if w["phase"] == "first_decode_step"]
with gzip.open(root / "trace.tsv.gz", "rt") as handle:
    rows = [line.split("\t") for line in handle if line.startswith(("kernel\t", "copy\t"))]
fig, axes = plt.subplots(2, 1, figsize=(11, 4.8), sharex=True, layout="constrained")
for ax, window in zip(axes, windows):
    start, end = window["start_ns"], window["end_ns"]
    events = [(r[0], int(r[1]), int(r[2]), int(r[4])) for r in rows if start <= int(r[1]) < end]
    streams = sorted({e[3] for e in events})
    for lane, stream in enumerate(streams):
        for kind, color in [("kernel", "#176b70"), ("copy", "#c15021")]:
            spans = [((a-start)/1e6, (b-a)/1e6) for k,a,b,s in events if s==stream and k==kind]
            ax.broken_barh(spans, (lane-.32,.64), facecolors=color)
    ax.axvline((end-start)/1e6, color="black", ls=":", lw=1)
    ax.set(yticks=range(len(streams)), yticklabels=[f"Stream {s}" for s in streams],
           title=f"Batch {window['batch']}    |    {window['kernels']:,} kernels")
axes[-1].set_xlabel("Milliseconds from decode boundary")
axes[0].legend(handles=[Patch(color="#176b70",label="Kernel"),Patch(color="#c15021",label="Copy")],loc="upper right")
fig.suptitle("NVIDIA L4   /   First decode step, Qwen2.5-0.5B FP16")
fig.savefig(root / "decode-step.png", dpi=170)
