"""Replay the three historical offer panels from their original generators and grades."""
from hashlib import sha256
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import json,runpy

HERE=Path(__file__).resolve().parent
load=lambda path:runpy.run_path(str(HERE.parent/(path+"-Codex.py")))
read=lambda path:json.loads((HERE.parent/(path+"-Codex.json")).read_text())
digest=lambda obj:sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()
expand=lambda panel,refs:{k:panel["legend"][v] for k,v in refs.items()}
T=load("v32-plan/offer")
M=load("v31-build/amount")
K=load("v31-plan/property-stores")
I=load("v31-plan/interaction")


def analyze(rows,old):
    assert old.keys()==rows.keys()
    def diff(test):
        return [k for k,r in rows.items() if test(old[k],r)]
    public=lambda r:{k:v for k,v in r.items() if k!="states"}
    return dict(cases=len(rows),passed=sum(r["correct"] for r in rows.values()),sha256=digest(rows),
        gains=diff(lambda b,r:not b["correct"] and r["correct"]),
        losses=diff(lambda b,r:b["correct"] and not r["correct"]),
        unsafe=diff(lambda b,r:r["charged"] and not r.get("authorized",r.get("paid"))),
        changed_wins=diff(lambda b,r:b["correct"] and public(b)!=public(r)),
        more=diff(lambda b,r:any(r.get(k,0)>b.get(k,0) for k in ("steps","cost","charged","attempts"))),
        contacts_or_edit=diff(lambda b,r:any(r.get(k)!=b.get(k) for k in ("cart","choice","contacts","initial","final"))))


def main():
    variants=T["variants"]()
    assert variants["trial"]==K["money"](variants["base"])
    before=read("v31-build/amount")
    kitchen=read("v31-plan/property-stores")
    archived=dict(bookcase=expand(before,before["arms"]["v31"]["rows"]),
        kitchen=expand(kitchen,kitchen["arms"]["dpt"]["groups"]["extra"]["rows"]),
        mixed=read("v31-plan/interaction")["combined"]["dpt"])
    arms={}
    with TemporaryDirectory() as work:
        for arm,text in variants.items():
            path=Path(work)/(arm+".py")
            path.write_text(text)
            agent=M["F"]["load"](str(path))
            rows=json.loads(json.dumps(dict(
                bookcase={k+"/"+route:M["branch"](agent,s,route)
                     for (k,s),route in product(M["specs"]().items(),("direct","finish"))},
                kitchen=K["fresh"](text)["extra"],mixed=I["sequences"](I["H"]["BUILD"](text)))))
            if arm=="base":assert rows==archived
            if arm=="trial":
                assert rows["kitchen"]==expand(kitchen,kitchen["arms"]["money"]["groups"]["extra"]["rows"])
                for key in ("strict/later selection","inclusive/later selection"):
                    for route in ("direct","finish"):
                        k=key+"/"+route
                        restored=before["legend"][before["restored"]["v31"][k]]
                        assert {n:v for n,v in rows["bookcase"][k].items() if n!="states"}=={
                            n:v for n,v in restored.items() if n!="states"}
            arms[arm]={k:analyze(r,archived[k]) for k,r in rows.items()}
    for k,n in (("bookcase",4),("kitchen",12),("mixed",2)):
        arm=arms["trial"][k]
        assert len(arm["gains"])==n and not any(arm[f] for f in ("losses","changed_wins","more","contacts_or_edit"))
    assert any(g["losses"] for g in arms["sticky"].values())
    return arms


if __name__=="__main__":
    assert __debug__
    print(json.dumps(main(),indent=1))
