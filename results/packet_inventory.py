"""Inventory of published power-cap experiments and controls (excludes peer-copy summaries)."""
from pathlib import Path


def packet_paths():
    root = Path(__file__).resolve().parent
    extra = root / "h200-b300-2026-12-01"
    return sorted(root.glob("*.json")) + [
        extra / device / name
        for device in ("h200", "b300")
        for name in ("control.json", "intervention.json")
    ]
