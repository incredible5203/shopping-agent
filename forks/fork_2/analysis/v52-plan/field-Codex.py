"""Re-stratify historical results. Never turn product count into store type or grant status."""
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
import csv, json, runpy
if hasattr(runpy,"_get_code_from_file"):
    runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
A=Path("forks/fork_2/analysis")
P=runpy.run_path(str(A/"v47-plan/paid-Codex.py"))
categorize=lambda n:"3+" if n>=3 else str(n)


def historical():
    panel,earlier,records=P["load"]()
    extract=json.loads((A/"v47-plan/extract-Codex.json").read_bytes())["tasks"]
    results=defaultdict(Counter)
    task={}
    for c in panel:
        k=c["task"]
        row=records[k]["result"]
        r=extract[k]
        assert row["verdict"]==r["verdict"]
        visible={x["aisle_name"] for x in c["products"]}
        requested={x["category"] for x in c["lines"]}
        assert len(requested)==len(c["lines"])
        proof=[x["criterion"] for x in c["lines"] if x.get("criterion")]
        dims=dict(race=str(c["race"]),mode=c["mode"],needed=categorize(len(requested)),
                  exposed=categorize(len(visible)),units=categorize(sum(x["qty"] for x in c["lines"])),
                  source=c["wording"],duty=("ask" if c["hidden"] is not None else "given")+(" + approval" if c["approval"] else ""),
                  evidence="+".join(sorted(set(x["evidence"] for x in proof))) or "no field")
        dims["catalog and target"]=dims["exposed"]+"/"+dims["needed"]
        dims["target and duty"]=dims["needed"]+"/"+dims["duty"]
        for dim,value in dims.items():
            b=results[dim+"/"+value]
            b.update(cases=1,passed=int(row["passed"]),previous=int(earlier[k]["result"]["passed"]),
                     complete_decline=int(r["last"]=="correct_order" and row["verdict"]=="false_decline"))
            b[row["verdict"]]+=1
        task[k]=[dims["catalog and target"],dims["duty"],row["verdict"],r["last"]]
    assert len(task)==540 and sum(r["result"]["passed"] for r in records.values())==277
    return dict(counts=results,tasks=task)


def observed():
    rows=list(csv.DictReader((A/"v51-race58/events-Codex.csv").open()))
    assert len(rows)==len({r["episode"] for r in rows})==180
    totals=defaultdict(Counter)
    for r in rows:
        for name in ("all",r["world"],"final lines/"+categorize(int(r["lines"])),
                     "evidence/"+("witness" if int(r["field"]) else "unknown"),
                     "dialogue/"+("list difficulty" if set(r["chat"])&{"U","S"} else "other")):
            b=totals[name]
            b.update(attempts=1,matched=int(r["match"]=="True"),notice=int("T" in r["chat"]),
                     paid_peer=int(r["spain"]=="passed"))
            b[r["outcome"]]+=1
    assert totals["all"]["passed"]==8 and totals["all"]["declined"]==140
    return totals


if __name__=="__main__":
    print(json.dumps(dict(simulated=historical(),race58=observed()),indent=1,sort_keys=True))
