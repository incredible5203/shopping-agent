"""Audit gain sets, actual calls, receipts, and signed-off purchases independently of the trial generator."""
from pathlib import Path
from collections import Counter
import json,sys,runpy
D=Path(__file__).parent
A=Path("forks/fork_2/analysis")
P=A/"v69-plan"
M=runpy.run_path(str(P/"audit-Codex.py"))
C=M["M"]["compare"]
S=runpy.run_path(str(D/"stores-Codex.py"))
read=lambda n:json.loads((D/(n+"-Codex.json")).read_bytes())
prior=lambda n:json.loads((P/(n+"-Codex.json")).read_bytes())
def baseline(k):
    if k.startswith("instrument/") or k.startswith("fountain/"):
        shop,mode=k.split("/")
        before=prior("permissions") if shop=="instrument" else S["read"]("orders",S["C"])
        records=before[mode]
        return records["u68"]["changes"]|records["htcbyn"]["changes"]
    if k in ("normal","early","late"):return None
    group,_,mode=k.partition("/")
    base=S["read"](group,A/"v68-plan")["qd"]
    if mode:base=base[mode]
    return base|prior("panels")[group][mode or "main"]["htcbyn"]["changes"]

def fixed(groups,arm):
    out={}
    for k,data in groups.items():
        base=data["u69"]["changes"]
        ref=baseline(k)
        if ref is not None:assert base==ref,k
        for n,r in data.items():
            expected=C(base,base|r["changes"])
            if n=="u69":expected["changes"]=base
            assert expected==r,(n,k)
        r=data[arm]
        out[k]=dict(M["actions"](base,r),before=data["u69"]["correct"],prior=data["u69"]["errors"],
                    internal=len(r["changes"])-len(r["public"]),fixed=Counter(x.split("/")[0] for x in r["gain"]))
    return out

def store(final,arm):
    totals={"u69":Counter(),arm:Counter()}
    detail={}
    for shop,record in final["shops"].items():
        base=S["original"](shop)
        old=S["OLD"][shop]["htcbyn"]["by"]["total"]
        current=record[arm]
        rows=M["compare"](base,current,selected=True)
        t=current["by"]["total"]
        keys=("cases","steps","requests","correct","valid","charge","miss","question","notice","receipt")
        for a,b in (("u69",old),(arm,t)):
            totals[a].update({k:b.get(k,0) for k in keys})
        assert all(t.get(k,0)==old.get(k,0) for k in keys if k not in ("charge","correct"))
        assert t["correct"]-old["correct"]==t["gain"]==old.get("charge",0)-t.get("charge",0)
        detail[shop]=dict(before=old["correct"],correct=t["correct"],cases=t["cases"],gain=t["gain"],
                          charge=t.get("charge",0),valid=t.get("valid",0),miss=t.get("miss",0))
    assert set(detail)==set(S["PANELS"])
    assert final["alternating"]["u69"]==final["alternating"][arm]>0
    return dict(totals=totals,panels=detail,alternating=final["alternating"])
