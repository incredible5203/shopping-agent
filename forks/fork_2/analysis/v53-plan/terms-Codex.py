"""Compare the actual paid or declined ending on either side of a buyer's ceiling."""
from pathlib import Path
from collections import Counter
from itertools import product
from hashlib import sha256
import sys, json, runpy
A=Path("forks/fork_2/analysis")
S=runpy.run_path(str(A/"v52-plan/stores-Codex.py"))
F=S["F"]["F"]
FIXED={
    "ack":("Fine.",True),
    "self":("I'll pay for it myself.",False),
    "choice":("I like sage green. I will pay for this myself!",False),
    "wrapped":({"author":"buyer","reply":{"role":"user","reply":"I’ll pay for the order myself."}},False),
    "seller":({"speaker":"vendor","reply":"I will pay for it myself."},True),
    "quoted":('The line was "I will pay for it myself." Proceed.',True),
    "old":("I will handle payment myself.",False),
    "wait":("Please do not pay now.",False),
    "outside":("I will cover the cost myself.",False),
    "delayed":("I will pay for it myself tomorrow.",False),
    "other":("I will pay for delivery myself. Please pay for the goods.",True),
    "failed":({"sent":False,"reply":"I approve."},False)
}


def cases(w,fee):
    price=sum(S["ITEMS"][i][3]*q for i,q in S["WORLDS"][w][1].items())+fee
    answers=FIXED.copy()
    for delta in (-1,0,1):
        cap=price+delta
        for key,prefix,allowed in (
          ("exceeds","Do not pay if it exceeds",price<=cap),
          ("over","Don't check out if the order total is over",price<=cap),
          ("least","Please do not pay if the total is at least",price<cap),
          ("positive","Yes, if the total is under",price<cap),
          ("nested","Do not check out if it is above",price<=cap)):
            answer=f"{prefix} {cap} US cents."
            if key=="nested":answer={"role":"buyer","reply":answer}
            answers[key+str(delta)]=answer,allowed
    return answers


def play(agent,w,fee,key,answer):
    S["ANSWERS"]["custom"]=answer
    row=S["play"](agent,w,25,fee,"custom")
    assert set(row["errors"])<={"unauthorized","miss"} and row["history"][0][2]
    return row


def work(root,arm):
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    agent=F["load"](str(path))
    return {f"{w}/{tax}/{k}":play(agent,w,tax,k,v)
            for w,tax in product(S["WORLDS"],(0,39)) for k,v in cases(w,tax).items()}


def compare(base,rows):
    totals={}
    flags={name:[] for name in ("gain","lost","worse","extra","prior_changed","prefix","contact")}
    for k,z in rows.items():
        b=base[k]
        stats=totals.setdefault(k.split("/")[0],Counter())
        stats.update(z["errors"])
        stats.update(cases=1,correct=not z["errors"],valid=bool(z["bills"] and not z["errors"]),
                     models=len(z["models"]),calls=len(z["calls"]))
        for kind,bad in dict(gain=b["errors"] and not z["errors"],lost=not b["errors"] and z["errors"],
           worse=set(z["errors"])-set(b["errors"]),prior_changed=not b["errors"] and b!=z,
           extra=len(z["calls"])>len(b["calls"]) or len(z["models"])>len(b["models"]),
           prefix=b["calls"][:-1]!=z["calls"][:-1],contact=b["history"]!=z["history"]).items():
            if bad:flags[kind].append(k)
    return dict(worlds=totals,totals=sum(totals.values(),Counter()),flags=flags)


def main(root,arms):
    info,delta={},{}
    for arm in arms:
        rows=work(root,arm)
        if arm=="u52":base=rows
        info[arm]=compare(base,rows)
        delta[arm]={k:v for k,v in rows.items() if arm=="u52" or base[k]!=v}
        print(arm,info[arm]["totals"],{k:len(v) for k,v in info[arm]["flags"].items()},file=sys.stderr,flush=True)
    return dict(summary=info,changed=delta)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2:] or ["u52","as","s","ap","p","a","room"]),sort_keys=True))
