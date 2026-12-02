"""Independent SQLite replay of the numeric JSON and rendered Markdown cards."""
import hashlib
import json
import math
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parent / "matched-token-energy-2026-12-02"
QUERY = """
WITH runs AS (
 SELECT value AS r,
   json_extract(value,'$.end.mJ')-json_extract(value,'$.start.mJ') AS mj,
   json_extract(value,'$.end.time_ns')-json_extract(value,'$.start.time_ns') AS ns,
   json_array_length(value,'$.ids') * :batch AS tokens,
   json_extract(value,'$.first.time_ns')-json_extract(value,'$.start.time_ns') AS ttft
 FROM json_each(:packet,'$.runs')
 WHERE json_extract(value,'$.batch')=:batch AND json_extract(value,'$.repeat') BETWEEN :lo AND :hi
), ranked AS (
 SELECT t.value AS ms, row_number() OVER (ORDER BY t.value) AS rn, count(*) OVER () AS n
 FROM runs, json_each(runs.r,'$.itl_ms') AS t
)
SELECT sum(mj)*0.001/sum(tokens) AS request_j_token,
 min(mj*0.001/tokens) AS repeat_min, max(mj*0.001/tokens) AS repeat_max,
 sum(tokens)*1e9/sum(ns) AS tokens_s, sum(mj)*1e6/sum(ns) AS mean_w,
 avg(ttft)*1e-6 AS ttft_ms,
 (SELECT ms FROM ranked WHERE rn=(50*n+99)/100) AS itl_p50_ms,
 (SELECT ms FROM ranked WHERE rn=(95*n+99)/100) AS itl_p95_ms,
 (SELECT max(ms) FROM ranked) AS itl_max_ms, count(*) AS repeats,
 (SELECT count(*) FROM ranked) AS steps FROM runs
"""


def verify(folder):
    raw = (folder/"evidence.json").read_bytes()
    packet = json.loads(raw)
    card = json.loads((folder/"card.json").read_bytes())
    place = json.loads((folder/"placement.json").read_bytes())
    doc = (folder/"card.md").read_text(encoding="utf8")
    if hashlib.sha256(raw).hexdigest() != place["evidence_sha256"] or card["placement"] != place:
        raise ValueError("Acquisition digest or placement mismatch")
    with sqlite3.connect(":memory:") as db:
        db.row_factory = sqlite3.Row
        a,b = packet["idle"]
        idle = (b["mJ"]-a["mJ"])*1e6/(b["time_ns"]-a["time_ns"])
        if not math.isclose(idle,card["idle_W"]) or f"**{idle:.2f} W**" not in doc:
            raise ValueError("Idle watts mismatch")
        for batch in (1,8):
            section = doc.split(f"## Batch {batch}\n")[1].split("## Batch")[0]
            rendered = [s.split("|")[2:-1] for s in section.splitlines() if s.startswith("| ")][1:]
            if len(rendered) != 9:
                raise ValueError("Missing rendered metrics")
            for col,(name,lo,hi) in enumerate([("Repeat 1",1,1),("Repeats 2–8",2,8),("All 8",1,8)]):
                row = db.execute(QUERY,dict(packet=raw.decode(),lo=lo,hi=hi,batch=batch)).fetchone()
                if row["repeats"] != hi-lo+1 or row["steps"] != 511*(hi-lo+1):
                    raise ValueError("Incorrect repeat or interval count")
                for index,key in enumerate(row.keys()[:-2]):
                    expected = row[key]
                    if (not math.isclose(expected,card["batches"][str(batch)][name][key],rel_tol=1e-12)
                            or rendered[index][col].strip() != format(expected,".4f" if index<3 else ".2f")):
                        raise ValueError(f"{folder.name}: {batch} / {name} / {key}")
    print(f"{folder.name}: digest, idle watts and 54 JSON and Markdown cells verified")


if __name__ == "__main__":
    for model in ("h200","b300-ac"):
        verify(ROOT/model)
