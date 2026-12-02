"""Rebuild the offline GPU Lottery registry after independent source-card replay."""
import json
import sys
from pathlib import Path

from verify_allocation_cards import verify
from verify_rehearsal_card import verify_rehearsal

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "docs/registry"
# Pin public evidence links to the reviewed archive revision.
REV = "f85fd6f23cce58826a0000c292f8d95f95ca915c"
WEB = f"https://github.com/manishklach/sentinel-telemetry/blob/{REV}/"
RAW = f"https://raw.githubusercontent.com/manishklach/sentinel-telemetry/{REV}/"
SOURCES = [
    "results/matched-token-energy-2026-12-02/h200",
    "results/matched-token-energy-2026-12-02/b300-ac",
    "results/l40s-dress-rehearsal-2026-12-02",
]


def main():
    entries = []
    for path in SOURCES:
        folder = ROOT / path
        card = json.loads((folder/"card.json").read_bytes())
        (verify if card["retrospective"] else verify_rehearsal)(folder)
        entries.append(dict(card=card, verification="MATCH", card_url=WEB+path+"/card.md",
                            evidence_url=RAW+path+"/evidence.json", placement_url=WEB+path+"/placement.json",
                            bundle_url=WEB.replace("/blob/", "/tree/")+path))
    exclusions = json.loads((DEST/"exclusions.json").read_bytes())
    dataset = dict(schema_version=1, evidence_revision=REV, provider="Runpod", batch=8,
                   headline_repeats=list(range(2,9)), entries=entries, exclusions=exclusions)
    content = json.dumps(dataset, ensure_ascii=False, indent=2)+"\n"
    template = (DEST/"index.template.html").read_text(encoding="utf8")
    outputs = {"registry.json":content, "index.html":template.replace("__REGISTRY_JSON__",content.replace("<","\\u003c"))}
    for name,data in outputs.items():
        target=DEST/name
        if "--check" in sys.argv:
            if not target.exists() or target.read_text(encoding="utf8")!=data:
                raise SystemExit(f"Stale generated file: {target}")
        else:
            target.write_bytes(data.encode("utf8"))


if __name__ == "__main__":
    main()
