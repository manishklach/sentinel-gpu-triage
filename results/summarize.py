"""Regenerate RESULTS.md from captured JSON packets in this directory."""
import json
from pathlib import Path
from statistics import median


root = Path(__file__).resolve().parent
lines = [
    "# Live GPU trials", "",
    "Each JSON link contains one captured hardware run. Device UUIDs are omitted.",
    "Control runs keep the configured limit unchanged. Their throughput is reported in synchronized 4096-square FP16 GEMMs per second.",
    "Repeated controls on one allocation measure within-device variability.", "",
    "| Packet | Canary | Outcome | Measured GEMMs/s |",
    "|---|---|---|---:|",
]
controls = []
for path in sorted(root.glob("*.json")):
    r = json.loads(path.read_text())
    phase = r.get("phase") or r.get("phases", {}).get("baseline", {})
    speed = phase.get("throughput")
    if speed is not None and r.get("kind") == "unchanged-limit control":
        controls.append(speed)
    outcome = r.get("error") or r.get("diagnosis", {}).get("finding") or "Control completed"
    value = f"{speed:.2f}" if speed is not None else "—"
    lines.append(f"| [{path.stem}]({path.name}) | {r['canary']['status']} | {outcome} | {value} |")
if controls:
    lines.extend(["", f"Completed controls: {len(controls)}. Median throughput: {median(controls):.2f} GEMMs/s."])
(root / "RESULTS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
