"""Verify the private inventory and export numeric evidence with a per-allocation alias."""
import argparse
import hashlib
import json
from pathlib import Path
import re


def export(raw, public, metadata):
    inventory = raw/"SHA256SUMS"
    physical = set()
    for row in inventory.read_text().splitlines():
        digest,name = row.split(maxsplit=1)
        p = (raw/name).resolve()
        if not p.is_relative_to(raw.resolve()) or hashlib.sha256(p.read_bytes()).hexdigest()!=digest:
            raise ValueError(f"Invalid acquisition inventory: {name}")
        physical.add(p)
    if physical != {p.resolve() for p in raw.rglob("*") if p.is_file() and p!=inventory}:
        raise ValueError("Incomplete acquisition inventory")
    uuid = json.loads((raw/"probe.json").read_bytes())["result"]["uuid"]["value"]
    if not re.fullmatch(r"GPU-[\da-fA-F-]{36}",uuid):
        raise ValueError("Invalid physical UUID")
    public.mkdir(exist_ok=True,parents=True)
    names = ["evidence.json","identity.csv","probe.json","dcgm.json","diagnostics.txt","topology.txt",
             "kv-health.json","gemm.json","canary-before-gemm.json","canary-before-kv.json","canary-final.json"]
    if (raw/"gemm-attempt-1/gemm.json").exists():
        names.append("gemm-attempt-1/gemm.json")
    if (raw/"native").is_dir():
        names.extend("native/"+p.name for p in sorted((raw/"native").iterdir()) if p.name!="SHA256SUMS")
    alias = metadata.get("gpu_alias", "allocation-gpu-0")
    hashes={}
    for name in names:
        text=(raw/name).read_text().replace(uuid,alias)
        if name.endswith("gemm.json"):
            obj=json.loads(text)
            for field in ("components","machine_logs"):
                obj.pop(field,None)
            text=json.dumps(obj,separators=(",",":"))
        elif name=="diagnostics.txt":
            text=re.sub(r"(?m)^(\s*(?:Serial Number|Board Serial|GPU Part Number)\s*:\s*).*$",r"\1[redacted]",text)
        if re.search(r"GPU-[0-9a-fA-F]{8}-[0-9a-fA-F-]{27}",text):
            raise ValueError("Unredacted GPU identity")
        data=text.encode()
        (public/name).parent.mkdir(exist_ok=True,parents=True)
        (public/name).write_bytes(data)
        hashes[name]=hashlib.sha256(data).hexdigest()
    if (public/"native").is_dir():
        inventory_data="".join(f"{digest}  {Path(name).name}\n" for name,digest in hashes.items() if name.startswith("native/"))
        (public/"native/SHA256SUMS").write_bytes(inventory_data.encode())
        hashes["native/SHA256SUMS"]=hashlib.sha256(inventory_data.encode()).hexdigest()
    metadata.update(evidence_sha256=hashes["evidence.json"],public_evidence_sha256=hashes,
                    acquisition_inventory_sha256=hashlib.sha256(inventory.read_bytes()).hexdigest())
    (public/"placement.json").write_text(json.dumps(metadata,indent=2)+"\n",encoding="utf8")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("raw","public","metadata"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    export(a.raw,a.public,json.loads(a.metadata.read_bytes()))
