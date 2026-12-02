"""Build retrospective inference cards from the matched-stack acquisition packets."""
import hashlib
import json
import math
from pathlib import Path

from summarize_token_energy import summarize

ROOT = Path(__file__).resolve().parent / "matched-token-energy-2026-12-02"
GROUPS = {"Repeat 1": [1], "Repeats 2–8": list(range(2, 9)), "All 8": list(range(1, 9))}
FIELDS = {
    "request_j_token": ("Gross request J/output token", 4),
    "repeat_min": ("Lowest repeat J/output token", 4),
    "repeat_max": ("Highest repeat J/output token", 4),
    "tokens_s": ("Output tokens/s", 2),
    "mean_w": ("Mean request W", 2),
    "ttft_ms": ("Mean model TTFT (ms)", 2),
    "itl_p50_ms": ("Inter-token p50 (ms)", 2),
    "itl_p95_ms": ("Inter-token p95 (ms)", 2),
    "itl_max_ms": ("Longest inter-token interval (ms)", 2),
}


def metrics(rows):
    joules, seconds, tokens, ttft, intervals, ratios = 0, 0, 0, [], [], []
    for r in rows:
        n = len(r["ids"]) * r["batch"]
        energy = (r["end"]["mJ"] - r["start"]["mJ"]) / 1000
        joules += energy
        tokens += n
        seconds += (r["end"]["time_ns"] - r["start"]["time_ns"]) / 1e9
        ttft.append((r["first"]["time_ns"] - r["start"]["time_ns"]) / 1e6)
        if len(r["itl_ms"]) != len(r["ids"]) - 1:
            raise ValueError("Incomplete inter-token timing")
        intervals.extend(r["itl_ms"])
        ratios.append(energy/n)
    intervals.sort()
    return dict(request_j_token=joules/tokens, repeat_min=min(ratios), repeat_max=max(ratios),
                tokens_s=tokens/seconds, mean_w=joules/seconds, ttft_ms=sum(ttft)/len(ttft),
                itl_p50_ms=intervals[math.ceil(.50*len(intervals))-1],
                itl_p95_ms=intervals[math.ceil(.95*len(intervals))-1], itl_max_ms=intervals[-1])


def build(directory, retrospective=True):
    raw = (directory / "evidence.json").read_bytes()
    packet = json.loads(raw)
    place = json.loads((directory / "placement.json").read_bytes())
    if hashlib.sha256(raw).hexdigest() != place["evidence_sha256"] or packet["gpu"] != place["gpu_type"]:
        raise ValueError("Placement or evidence mismatch")
    idle = summarize(packet)["idle_W"]
    if packet["protocol"]["repeats"] != 8 or packet["protocol"]["batches"] != [1, 8]:
        raise ValueError("Unexpected protocol")
    card = dict(retrospective=retrospective, gpu=packet["gpu"], placement=place, model=packet["model"],
                model_revision=packet["revision"], idle_W=idle, batches={})
    title = "Retrospective allocation card" if retrospective else "Dress rehearsal allocation card"
    identity = "The packet contains no physical GPU UUID." if retrospective else "The public bundle uses an allocation-scoped GPU alias."
    lines = [f"# {packet['gpu']} · {title}", "",
             f"{place['data_center_id']} · {place['region']} · {place['created_at']} · Pod `{place['pod_id']}`", "",
             f"Loaded-model idle **{idle:.2f} W** over a nominal 15 seconds. One allocation. {identity}",
             "", f"{packet['model']} at `{packet['revision']}`, {packet['dtype']}, PyTorch {packet['torch']}, CUDA {packet['cuda']}, Transformers {packet['transformers']}. Each sequence used a 128-token prompt and generated 512 tokens."]
    for batch in (1, 8):
        groups = {name: metrics([r for r in packet["runs"] if r["batch"] == batch and r["repeat"] in repeats])
                  for name, repeats in GROUPS.items()}
        card["batches"][str(batch)] = groups
        lines += ["", f"## Batch {batch}", "", "| Metric | Repeat 1 | Repeats 2–8 | All 8 |", "|---|---:|---:|---:|"]
        for key, (label, decimals) in FIELDS.items():
            lines.append("| " + " | ".join([label] + [f"{g[key]:.{decimals}f}" for g in groups.values()]) + " |")
    lines += ["", "Full-request energy includes GPU idle draw and prefill. Ratios pool totals before division. TTFT averages one model-side first-token time per request. Inter-token percentiles use nearest rank across all adjacent step intervals in the column (511 per repeat, counted once per batch step). The middle column is a prespecified repeat subset for this replay; stabilization was not tested.", "",
              "This historical packet covers inference. GEMM, NVLink, ECC history, KV tensor sizes and responsiveness have no observations in this bundle." if retrospective else "Additional workload and diagnostic fields appear below.", "",
              "[Acquisition packet](evidence.json) · [Placement and SHA-256](placement.json) · [Machine-readable card](card.json)", ""]
    (directory / "card.md").write_text("\n".join(lines), encoding="utf-8")
    (directory / "card.json").write_text(json.dumps(card, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")


if __name__ == "__main__":
    for folder in ("h200", "b300-ac"):
        build(ROOT / folder)
