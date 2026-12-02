"""Render the native diagnostic figures from the verified registry and raw timings."""
import json
from pathlib import Path
from urllib.parse import urlsplit

import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.lines import Line2D

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
registry = json.loads((ROOT/"docs/registry/registry.json").read_bytes())
entries = [d for d in registry["diagnostics"] if "card_url" not in d]
labels = [d["summary"]["gpu"].removeprefix("NVIDIA ") for d in entries]
plt.rcParams.update({"figure.facecolor":"#faf9f5","axes.facecolor":"#faf9f5","font.size":10,
                     "axes.spines.top":False,"axes.spines.right":False})
fig, ax = plt.subplots(figsize=(9,4),layout="constrained")
for i,d in enumerate(entries):
    path=urlsplit(d["evidence_url"]).path.split(registry["evidence_revision"]+"/",1)[1]
    rows=[json.loads(line) for line in (ROOT/path).read_text().splitlines()]
    times=sorted(t*1000 for t in rows[1]["elapsed_ms"])
    ax.plot(times,[i+(j%5-2)*.035 for j in range(len(times))],"o",color="#468881",ms=4,alpha=.65)
    for metric,marker,color in [("median_ms","D","#183a39"),("p95_ms","|","#ad4629")]:
        ax.plot(d["summary"][metric]*1000,i,marker=marker,ms=14 if marker=="|" else 6,color=color,mew=2)
ax.set(yticks=range(len(labels)),yticklabels=labels,xlabel="GPU event time (µs)",ylim=(2.5,-.5))
ax.grid(axis="x",alpha=.18)
ax.legend(handles=[Line2D([],[],marker=m,linestyle="",color=c,label=t) for m,c,t in
                   [("o","#468881","Launch"),("D","#183a39","Median"),("|","#ad4629","p95")]],ncol=3)
ax.set_title("One warm-up, then 32 launches per allocation",loc="left")
fig.savefig(HERE/"native-kernel-times.png",dpi=160)
plt.close(fig)
fields=["ecc_volatile_corrected","ecc_volatile_uncorrected","ecc_aggregate_corrected","ecc_aggregate_uncorrected"]
fig,ax=plt.subplots(figsize=(9,3.2),layout="constrained")
for y,d in enumerate(entries):
    s=d["summary"]
    for x,f in enumerate(fields+["ring"]):
        if f=="ring":
            assert s[f]["errno"]==1
            label,color="EPERM","#efd2bf"
        else:
            a,b=s["before"][f],s["after"][f]
            if isinstance(a,int) and isinstance(b,int):
                label,color=f"{a} → {b}","#cee4de"
            else:
                assert a==b and a["nvml_code"]==3
                label,color="Unsupported","#e7e6e2"
        ax.add_patch(plt.Rectangle((x-.49,y-.48),.98,.96,color=color))
        ax.text(x,y,label,ha="center",va="center")
ax.set(xlim=(-.5,4.5),ylim=(2.5,-.5),yticks=range(3),yticklabels=labels,xticks=range(5),
       xticklabels=["Volatile\ncorrected","Volatile\nuncorrected","Aggregate\ncorrected","Aggregate\nuncorrected","Linux\nkernel ring"])
ax.set_title("ECC before → after and kernel log access",loc="left")
ax.tick_params(length=0,pad=6)
for spine in ax.spines.values(): spine.set_visible(False)
fig.savefig(HERE/"native-counter-visibility.png",dpi=160)
