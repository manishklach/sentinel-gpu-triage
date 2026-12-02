"""Rebuild the offline GPU Lottery registry after independent source-card replay."""
import json
import sys
from pathlib import Path

from verify_native_diagnostics import verify as verify_native
from verify_allocation_cards import verify
from verify_rehearsal_card import verify_rehearsal

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "docs/registry"
# Pin public evidence links to the reviewed archive revision.
REV = "b0faa9ac9bd70014bcdd4800ba395fd6aeef768b"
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
    diagnostics = []
    for path in ("results/native-a40-2026-12-02", "results/native-h200-b300-2026-12-02/h200",
                 "results/native-h200-b300-2026-12-02/b300-ac"):
        folder = ROOT / path
        summary = verify_native(folder / "bundle")
        placement = json.loads((folder / "placement.json").read_bytes())
        if (summary != json.loads((folder / "summary.json").read_bytes()) or
                placement["pod_id"] != (folder / "bundle/pod-id.txt").read_text().strip() or
                placement["gpu_type"] != summary["gpu"]):
            raise ValueError(f"Diagnostic summary or placement mismatch: {path}")
        diagnostics.append(dict(summary=summary, placement=placement, verification="MATCH",
                                evidence_url=RAW+path+"/bundle/kernel.ndjson",
                                bundle_url=WEB.replace("/blob/", "/tree/")+path+"/bundle"))
    exclusions = json.loads((DEST/"exclusions.json").read_bytes())
    dataset = dict(schema_version=1, evidence_revision=REV, provider="Runpod", batch=8,
                   headline_repeats=list(range(2,9)), entries=entries, diagnostics=diagnostics, exclusions=exclusions)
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
