"""Regenerate RESULTS.md from captured JSON packets in this directory."""
import json
import sys
from pathlib import Path
from statistics import median
from collections import defaultdict

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from results.packet_inventory import packet_paths

packets = packet_paths()
root = Path(__file__).resolve().parent
lines = [
    "# Live GPU trials", "",
    f"This index covers {len(packets)} power-cap and control packets. Each link contains one captured hardware run. Device UUIDs are omitted.",
    "Control runs keep the configured limit unchanged. Their throughput is reported in synchronized 4096-square FP16 GEMMs per second.",
    "Repeated controls on one allocation measure within-device variability.", "",
    "| Packet | Canary | Outcome | Baseline GEMMs/s | Slowdown |",
    "|---|---|---|---:|---:|",
]
controls = defaultdict(list)
paced = defaultdict(list)
for path in packets:
    relative = path.relative_to(root)
    label = path.stem if relative.parent == Path(".") else f"{path.parent.name.upper()} {path.stem}"
    r = json.loads(path.read_text())
    phase = r.get("phase") or r.get("phases", {}).get("baseline", {})
    speed = phase.get("throughput")
    model = r.get("model") or r.get("probe", {}).get("name", {}).get("value", "unknown")
    if speed is not None and r.get("kind") == "unchanged-limit control":
        controls[model].append(speed)
    outcome = r.get("error") or r.get("diagnosis", {}).get("finding") or "Control completed"
    value = f"{speed:.2f}" if speed is not None else "—"
    loss = r.get("diagnosis", {}).get("throughput_loss_percent")
    if r.get("kind") == "software-paced negative control" and loss is not None:
        paced[model].append(r["diagnosis"])
    loss_text = f"{loss:.2f}%" if loss is not None else "—"
    lines.append(f"| [{label}]({relative.as_posix()}) | {r['canary']['status']} | {outcome} | {value} | {loss_text} |")
if controls:
    lines.extend(["", "## Unchanged-limit controls", "",
                  "| GPU | Completed | Minimum | Median | Maximum |",
                  "|---|---:|---:|---:|---:|"])
    for model, speeds in sorted(controls.items()):
        lines.append(f"| {model} | {len(speeds)} | {min(speeds):.2f} | {median(speeds):.2f} | {max(speeds):.2f} |")
if paced:
    lines.extend(["", "## Software-paced negative controls", "",
                  "Only completed three-phase acquisitions enter this table. The ground truth is an injected host delay. Trials with insufficient counter telemetry remain visible as abstentions.", "",
                  "| GPU | Completed | Insufficient telemetry | Attributed to cap | Median throughput loss |",
                  "|---|---:|---:|---:|---:|"])
    for model, diagnoses in sorted(paced.items()):
        flagged = sum(d["finding"] == "power-cap slowdown supported" for d in diagnoses)
        abstained = sum(d["finding"] == "insufficient telemetry" for d in diagnoses)
        loss = median(d["throughput_loss_percent"] for d in diagnoses)
        lines.append(f"| {model} | {len(diagnoses)} | {abstained} | {flagged} | {loss:.2f}% |")
(root / "RESULTS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
