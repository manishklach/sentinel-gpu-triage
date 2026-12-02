"""Independent checks of a rehearsal's public evidence and displayed inference metrics."""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path

from verify_allocation_cards import verify


def check(condition, message):
    if not condition:
        raise ValueError(message)


def verify_rehearsal(folder):
    def read(name):
        return json.loads((folder/name).read_bytes())
    verify(folder)
    card = read("card.json")
    manifest = read("placement.json")["public_evidence_sha256"]
    for name, digest in manifest.items():
        check(hashlib.sha256((folder/name).read_bytes()).hexdigest()==digest, name)
    raw=read("evidence.json")
    check(len(raw["runs"])==16 and [r["batch"] for r in raw["runs"]]==[1,8,8,1]*4, "repeat order")
    check(len(raw["prompt_ids"])==128 and all(len(r["ids"])==512 for r in raw["runs"]), "token lengths")
    check(raw["revision"]=="060db6499f32faf8b98477b0a26969ef7d8b9987" and
          raw["model"]=="Qwen/Qwen2.5-0.5B" and raw["gpu"]==card["placement"]["gpu_type"],"workload identity")
    rows=[r for r in raw["runs"] if r["batch"]==8 and r["repeat"]>1]
    seconds=sum(r["end"]["time_ns"]-r["start"]["time_ns"] for r in rows)*1e-9
    cost=card["placement"]["hourly_usd"]*seconds*1e6/(3600*7*512*8)
    check(math.isclose(card["usd_per_million_batch8"],cost),"cost")
    for batch in (1,8):
        subset=[r for r in raw["runs"] if r["batch"]==batch and r["repeat"] in range(2,9)]
        joules=sum((r["end"]["mJ"]-r["first"]["mJ"])/1000 for r in subset)
        count=sum((len(r["ids"])-1)*batch for r in subset)
        check(math.isclose(card["decode_j_per_output_token_repeats_2_8"][str(batch)],joules/count),"decode energy")
    control=read("gemm.json")
    check(control["kind"]=="unchanged-limit control","control")
    phase=control["phases"].get("baseline") or control["attempt"]
    samples=phase["samples"]
    first,last=samples[0],samples[-1]
    values=dict(throughput=phase["iterations"]/phase["elapsed_s"],limit_w=first["limit_w"],
                sm_clock_mhz=sum(s["clock_mhz"] for s in samples)/len(samples),
                throttle_fraction=(last["cap_us"]-first["cap_us"])/((last["t"]-first["t"])*1e6))
    for k,v in values.items():
        if k=="throttle_fraction" and v>1:
            check(card["gemm"][k] is None and control["error"]=="Counter delta outside measurement interval",k)
        else:
            check(math.isclose(card["gemm"][k],v,rel_tol=1e-10),k)
    expected=[i*i+3 for i in range(1024)]
    for c in [control["canary"]]+[read(f)["result"] for f in card["canaries"]]:
        check(c["expected"]==c["observed"]==expected and c["status"]=="pass","canary")
    kv=read("kv-health.json")
    for r in kv["runs"]:
        for name in ("prefill","end"):
            s=r["kv_cache"][name]
            total=sum(math.prod(t["shape"])*2 for layer in s["layers"] for t in layer.values())
            np=len(kv["prompt_ids"]) + (len(r["ids"])-1 if name=="end" else 0)
            k=card["kv_cache"][str(r["batch"])][name]
            check(k==dict(bytes=total,positions_per_sequence=np,layers=len(s["layers"]),
                          bytes_per_cached_token=total/(r["batch"]*np)), "cache")
    probes=[s["probe"] for s in kv["samples"]]
    win=kv["health_window"]
    duration=win["end_ns"]-win["start_ns"]
    classified=Counter()
    for a,b in zip(probes,probes[1:]):
        gap=b["time_ns"]-a["time_ns"]
        if a["state"]==b["state"] and 0<gap<=kv["protocol"]["sample_ms"]*2e6:
            classified[a["state"]]+=gap
    h=card["responsiveness"]
    check(all(p["uuid"]==win["uuid"] for p in probes),"probe identity")
    check(all(h["probe_counts"][s]==sum(p["state"]==s for p in probes) for s in h["probe_counts"]),"probe counts")
    obs=classified["healthy"]+classified["failed"]
    check(h["interval_ns"]==dict(healthy=classified["healthy"],failed=classified["failed"],unobserved=duration-obs),"coverage intervals")
    check(math.isclose(h["coverage_pct"],100*obs/duration) and math.isclose(h["observed_availability_pct"],100*classified["healthy"]/obs),"responsiveness")
    check(card["dcgm_counts"]==Counter(v["status"] for v in read("dcgm.json").values()),"DCGM status counts")
    if (folder/"native").is_dir():
        from verify_native_diagnostics import verify as verify_native
        native=verify_native(folder/"native")
        check(native==card["native_diagnostics"] and native["gpu"]==raw["gpu"] and
              native["before"]["uuid"]==win["uuid"]==card["placement"]["gpu_alias"],"native diagnostic identity")
    print("MATCH: source inventory, workload, cost, GEMM, four canaries, cache and responsiveness")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    verify_rehearsal(parser.parse_args().folder)
