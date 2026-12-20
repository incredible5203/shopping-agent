"""Audit gain sets, actual calls, receipts, and signed-off purchases independently of the trial generator."""
from pathlib import Path
from functools import lru_cache
import runpy
if hasattr(runpy,"_get_code_from_file"):
    runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
from collections import Counter
import json,sys
D=Path(__file__).parent
A=Path("forks/fork_2/analysis")
P=A/"v70-plan"
M=runpy.run_path(str(P/"audit-Codex.py"))
C=M["R"]["C"]
S=runpy.run_path(str(D/"stores-Codex.py"))
read=lambda n:json.loads((D/(n+"-Codex.json")).read_bytes())
prior=lambda n:json.loads((P/(n+"-Codex.json")).read_bytes())
def baseline(k):
    if k.startswith("prior/"):e=prior("rights")[k[6:]]
    elif k.startswith("drum/"):e=S["read"]("orders",S["C"])[k[5:]]
    else:
        assert k in ("normal","early","late"),k
        return None
    return e["u69"]["changes"]|e["cgqvprdt"]["changes"]

def fixed(groups,arm):
    out={}
    for k,data in groups.items():
        base=data["u70"]["changes"]
        ref=baseline(k)
        if ref is not None:assert base==ref,k
        for n,r in data.items():
            expected=C(base,base|r["changes"])
            if n=="u70":expected["changes"]=base
            assert expected==r,(n,k)
        r=data[arm]
        out[k]=dict(M["actions"](base,r),before=data["u70"]["correct"],prior=data["u70"]["errors"],
                    internal=len(r["changes"])-len(r["public"]),fixed=Counter(x.split("/")[0] for x in r["gain"]))
    return out

def store(final,arm):
    totals={"u70":Counter(),arm:Counter()}
    detail={}
    for shop,record in final["shops"].items():
        base=S["original"](shop)
        old=S["OLD"][shop]["cgqvprdt"]["by"]["total"]
        current=record[arm]
        rows=M["compare"](base,current,selected=True)
        t=current["by"]["total"]
        keys=("cases","steps","requests","correct","valid","charge","miss","question","notice","receipt")
        for a,b in (("u70",old),(arm,t)):
            totals[a].update({k:b.get(k,0) for k in keys})
        assert all(t.get(k,0)==old.get(k,0) for k in keys if k not in ("charge","correct"))
        assert t["correct"]-old["correct"]==t["gain"]==old.get("charge",0)-t.get("charge",0)
        detail[shop]=dict(before=old["correct"],correct=t["correct"],cases=t["cases"],gain=t["gain"],
                          charge=t.get("charge",0),valid=t.get("valid",0),miss=t.get("miss",0))
    assert set(detail)==set(S["PANELS"])
    assert final["alternating"]["u70"]==final["alternating"][arm]>0
    return dict(totals=totals,panels=detail,alternating=final["alternating"])
