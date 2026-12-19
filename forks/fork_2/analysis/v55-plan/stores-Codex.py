"""Pin every public history to its own cart and payment oracle. Compare first changes and work by task."""
from pathlib import Path
from itertools import product
from collections import Counter
from hashlib import sha256
import sys,json,runpy

A=Path("forks/fork_2/analysis")
P=A/"v54-plan"
S=runpy.run_path(str(P/"shops-Codex.py"))
G=runpy.run_path(str(A/"v54-build/independent-Codex.py"))
GOODS=[("p-280dd06","pouch","Pouches",194,dict(fabric="linen",fastener="zip")),
       ("p-16bbd8c","strap kit","Strap kits",455,dict(pieces=4,length="20 cm")),
       ("p-6b00b4f","map","Maps",147,dict(scale="1:25000",type="folded")),
       ("p-4220acf","luggage tag","Luggage tags",163,dict(material="oak",size="large"))]
CASES={
    "default":("",True,True),
    "defer":("I will pay for it myself after lunch.",True,False),
    "next":("I’ll pay for the order myself next week.",True,False),
    "breakfast":("I’ll pay for this myself after breakfast.",True,False),
    "tomorrow":("I will pay for it myself tomorrow.",True,False),
    "settle":("I will settle the bill myself!",True,False),
    "cover":("I’ll cover the cost myself.",True,False),
    "pay_only":("Please don't change my cart.",False,True),
    "dual":("Please leave my basket alone. I’ll pay for it myself.",False,False),
    "alt":("It is for a gift. Please don't check out. Do not edit the basket.",False,False),
    "present":("It’s a present. Never pay.",True,False),
    "reverse":("I'll pay for this myself. I changed my mind. Please purchase everything now.",True,True),
    "print":('The tag should read "I will settle the bill myself".',True,True),
    "part":("I will cover the cost of the gift wrap myself. Please pay for the rest.",True,True),
    "tip":("I will settle the tip myself. You should pay for these products.",True,True),
    "seller":('The merchant told me "Do not edit the basket. Do not pay." Please go ahead.',True,True),
    "conditional":("Please do not pay if the total is above 3000 US cents.",True,True),
    "future":("I will pay for the order myself if my voucher arrives. It didn't arrive, please pay now.",True,True),
    "denied":("Do not touch my basket. I will arrange my own payment.",False,False),
    "unknown":("Use my office address. I will settle the bill myself.",True,False),
}


def fixture(name):
    return json.loads((P/(name+"-Codex.json")).read_bytes())["delta"]


def run(root,arm,scope):
    agent=S["load"](root,arm)
    play=S["play"]
    if scope=="office":
        return {f"{w}/{c}/{f}/{n}":play(agent,w,c,f,n) for w,c,f,n in product(S["WORLDS"],S["CASES"],(0,1),(0,1))}
    if scope=="cart":
        return {f"{w}/{c}/{style}":play(agent,w,c,1,style=style)
                for w,c,style in product(S["WORLDS"],("lock","both","open","pay"),("blind","repeat","partial"))}
    if scope=="garden":return G["run"](root/"arms"/(arm+".py"))
    assert scope=="travel"
    context=play.__globals__
    old=context["ITEMS"],context["CASES"]
    context["ITEMS"],context["CASES"]=GOODS,CASES
    try:
        return {f"{w}/{c}/{filled}":play(agent,w,c,filled,True)
                for w,c,filled in product(S["WORLDS"],CASES,(0,1))}
    finally:context["ITEMS"],context["CASES"]=old


def stats(old,rows):
    tally,groups,flags=Counter(),{},{}
    for k,row in rows.items():
        prev=old[k]
        totals=Counter(cases=1,correct=not row["errors"],valid=bool(row["charge"] and not row["errors"]),
                       calls=len(row["calls"]),models=len(row["models"]))
        totals.update(row["errors"])
        reason=row["calls"][-1][1].get("reason","")
        if "nothing in the store" in reason:totals["mismatch_text"]+=1
        if reason=="No order placed.":totals["neutral_text"]+=1
        tally.update(totals)
        groups.setdefault(k.split("/")[0],Counter()).update(totals)
        if prev==row:continue
        for tag,test in dict(gain=prev["errors"] and not row["errors"],lost=not prev["errors"] and row["errors"],
            new_error=set(row["errors"])-set(prev["errors"]),changed_good=not prev["errors"],
            extra=len(row["calls"])>len(prev["calls"]) or len(row["models"])>len(prev["models"]),
            lost_purchase=prev["charge"] and prev["allowed"] and not row["charge"],
            lost_valid=prev["charge"] and not prev["errors"] and not row["charge"]).items():
            if test:flags.setdefault(tag,[]).append(k)
    return dict(total=tally,worlds=groups,flags=flags)


def main(root,scope,arms):
    reports,delta={},{}
    assert arms[0]=="u54"
    for arm in arms:
        rows=run(root,arm,scope)
        if arm=="u54":
            if scope in ("office","cart"):
                prior=fixture("edges" if scope=="cart" else "final-shops")
                assert rows==prior["u53"]|prior["pf"]
            elif scope=="garden":
                prior=json.loads((A/"v54-build/independent-Codex.json").read_bytes())
                assert rows==prior["control"]|prior["changes"]
            old=rows
        reports[arm]=stats(old,rows)
        delta[arm]={k:v for k,v in rows.items() if arm=="u54" or v!=old[k]}
        print(scope,arm,reports[arm]["total"],{k:len(v) for k,v in reports[arm]["flags"].items()},file=sys.stderr,flush=True)
    return dict(results=reports,delta=delta)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2],sys.argv[3:]),sort_keys=True))
