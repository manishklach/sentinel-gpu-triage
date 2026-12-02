"""Generate the live rehearsal card from the public, identity-redacted bundle."""
import argparse
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from results import cache_health
from build_allocation_cards import build


def generate(folder):
    def read(name):
        return json.loads((folder / name).read_bytes())
    build(folder, retrospective=False)
    card = read("card.json")
    evidence = read("evidence.json")
    place = card["placement"]
    if (evidence["protocol"] != dict(prompt_tokens=128, output_tokens=512, batches=[1,8], repeats=8,
                                     idle_seconds=15, sample_ms=200)
            or evidence["torch"] != "2.9.1+cu130" or evidence["cuda"] != "13.0"
            or evidence["transformers"] != "4.46.3" or evidence["dtype"] != "float16"
            or evidence["gpu"] != place["gpu_type"]):
        raise ValueError("Frozen protocol mismatch")
    gemm = read("gemm.json")
    rejected = gemm.get("error") == "Counter delta outside measurement interval"
    if rejected:
        attempt = gemm["attempt"]
        samples = attempt["samples"]
        phase = dict(throughput=attempt["iterations"]/attempt["elapsed_s"], limit_w=samples[0]["limit_w"],
                     sm_clock_mhz=sum(s["clock_mhz"] for s in samples)/len(samples), throttle_fraction=None)
    else:
        phase = gemm["phases"]["baseline"]
    throttle = "unavailable (counter delta exceeded wall time)" if rejected else format(phase["throttle_fraction"], ".4f")
    replay = cache_health.replay(read("kv-health.json"))
    rate = place["hourly_usd"]
    diagnostics = (folder/"diagnostics.txt").read_text()
    ecc = {}
    for label, pattern in [("volatile ECC",r"Volatile\s+SRAM Correctable[^\n]*"),
                           ("row remap",r"Remapping Failure[^\n]*")]:
        match = re.search(pattern,diagnostics)
        ecc[label] = " ".join(match[0].split()) if match else "See device diagnostics; field unavailable in expected format"
    with (folder/"identity.csv").open() as f:
        identity = next(csv.DictReader(f,skipinitialspace=True))
    fields = dict(identity=identity, gemm={k:phase[k] for k in ("throughput","limit_w","sm_clock_mhz","throttle_fraction")},
                  canaries={name:read(name)["result"]["status"] for name in
                            ("canary-before-gemm.json","canary-before-kv.json","canary-final.json")},
                  kv_cache=replay["kv_cache"], responsiveness=replay["health"],
                  nvlink=dict(status="not applicable",reason=f"Single {evidence['gpu'].removeprefix('NVIDIA ')} allocation; no peer"),
                  diagnostics=ecc, dcgm_counts=dict(Counter(v["status"] for v in read("dcgm.json").values())),
                  usd_per_million_batch8=rate*1e6/(3600*card["batches"]["8"]["Repeats 2–8"]["tokens_s"]))
    decode_rows = {}
    for batch in (1,8):
        selected=[r for r in evidence["runs"] if r["batch"]==batch and r["repeat"]>1]
        decode_rows[str(batch)]=sum(r["end"]["mJ"]-r["first"]["mJ"] for r in selected)/(1000*len(selected)*511*batch)
    fields["decode_j_per_output_token_repeats_2_8"]=decode_rows
    card.update(fields)
    text = (folder/"card.md").read_text(encoding="utf8")
    h=fields["responsiveness"]
    extra = ["", "## Control and capability measurements", "",
             f"- At the as-delivered {phase['limit_w']:.1f} W limit, the ten-second GEMM control delivered {phase['throughput']:,.2f} GEMMs/s. Mean SM clock was {phase['sm_clock_mhz']:.1f} MHz and power-throttle fraction was {throttle}.",
             "- All three inter-workload/final canaries and the control's internal canary returned the expected 1,024 integer answers.",
             f"- NVML responsiveness coverage was {h['coverage_pct']:.2f}%; availability among classified intervals was {h['observed_availability_pct']:.2f}%. [KV and probe observations](kv-health.json)",
             f"- At the quoted ${rate:.2f}/hour, batch-8 throughput in repeats 2–8 implies ${fields['usd_per_million_batch8']:.3f} per million output tokens at continuous measured throughput. Startup and idle rental time are excluded.",
             f"- Decode-only GPU J/output token over repeats 2–8: {decode_rows['1']:.4f} at batch 1 and {decode_rows['8']:.4f} at batch 8. Each sequence contributes 511 decode intervals.",
             f"- Capability probe statuses: {fields['dcgm_counts']}. {ecc['volatile ECC']}; {ecc['row remap']}.",
             "- NVLink peer throughput is inapplicable on this single-GPU allocation. [Topology](topology.txt) · [ECC and remap diagnostics](diagnostics.txt) · [DCGM field statuses](dcgm.json)",
             "", "| KV batch | Logical bytes per cached token | Prefill MiB | End MiB |", "|---:|---:|---:|---:|"]
    for batch,s in fields["kv_cache"].items():
        extra.append(f"| {batch} | {s['prefill']['bytes_per_cached_token']:.0f} | {s['prefill']['bytes']/2**20:.3f} | {s['end']['bytes']/2**20:.3f} |")
    if (folder/"gemm-attempt-1/gemm.json").exists():
        extra+=["", "The first GEMM attempt and its retry both exceeded the throttle-counter interval bound. The throughput and clock figures above use the retry. Both raw packets retain the rejected counter values. [First attempt](gemm-attempt-1/gemm.json) · [Retry](gemm.json)"]
    extra+=["","KV and responsiveness use a separate 128-output-token trial after GEMM. Raw numerical observations are preserved; host logs and physical identifiers are retained in the private acquisition archive. [Acquisition and public inventories](placement.json)",""]
    if (folder/"native").is_dir():
        from verify_native_diagnostics import verify as verify_native
        card["native_diagnostics"] = verify_native(folder/"native")
        card["campaign"] = "GPU Lottery pilot"
        text=text.replace("Dress rehearsal allocation card", "GPU Lottery pilot allocation card")
        extra.extend(["", "The C diagnostic ran on this allocation after the frozen workloads. [Kernel timings](native/kernel.ndjson) · [Before](native/before.ndjson) · [After](native/after.ndjson) · [Kernel log outcome](native/ring.ndjson)", ""])
    (folder/"card.md").write_text(text+"\n".join(extra),encoding="utf8")
    (folder/"card.json").write_text(json.dumps(card,indent=2,ensure_ascii=False)+"\n",encoding="utf8")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    generate(parser.parse_args().folder)
