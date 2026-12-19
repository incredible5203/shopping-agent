"""Trace mechanism changes and verify that the reason field never switches dispatch mode."""
from pathlib import Path
from itertools import product
from copy import deepcopy
from collections import Counter
import json,sys,runpy

A=Path("forks/fork_2/analysis")
P=A/"v54-plan"
S=runpy.run_path(str(P/"shops-Codex.py"))
Q=runpy.run_path(str(P/"paths-Codex.py"))
B=runpy.run_path(str(A/"v54-build/boundaries-Codex.py"))
T=runpy.run_path(str(Path(__file__).with_name("stores-Codex.py")))
V=B["S"]
NEUTRAL="No order placed."


def texts(pair):
    results={}
    for shared,reason,kind in product((False,True),("payment","edit","other"),
            ("free","short","fixed","minimum","optional","pattern","quiet","wrong","other_role","unrelated","contact","literal")):
        ep,_=V["setup"](pair,[],[])
        ep.request="Buy a basin. Leave my cart alone. I will pay for this myself."
        ep.mandate=ep.request_scope()
        name=ep.role("refuse")
        if shared:ep.roles["buy"]=name
        if kind=="other_role":ep.roles["cart"]=name
        if kind=="unrelated":ep.request="Buy a basin."
        if kind=="contact":ep.msg_used=1
        if kind=="literal":ep.request='Buy a basin. Print "I will pay for this myself".'
        ep.edit_hold="Shopping cancelled" if reason=="edit" else ""
        ep.checkout_blocked="Payment withheld" if reason=="payment" else "Insufficient evidence"
        ep.held_call=ep.edit_hold or ep.checkout_blocked
        key="reason" if kind!="wrong" else "status"
        spec=dict(type="string")
        if kind=="short":spec["maxLength"]=7
        if kind=="fixed":spec["enum"]=["close","send"]
        if kind=="pattern":spec["pattern"]="^Sorry"
        if kind=="minimum":spec["minLength"]=40
        ep.schemas[name]=dict(properties={key:spec},required=[] if kind=="optional" else [key])
        ep.brief.update(buy_args={key:NEUTRAL},refuse_args={} if kind=="optional" else {key:"close"},quiet_decline=kind!="quiet")
        args=ep.quiet(name,ep.brief["refuse_args"])
        results[f"{int(shared)}/{reason}/{kind}"]=dict(args=args,classified=ep.ending_action(name,args))
    return results


def recognize(pair):
    rows={}
    cases={
     "later":"I'll pay for this myself after work.",
     "next":"I will pay for the order myself next month.",
     "punctuation":"I’ll cover the cost myself!",
     "gift":"It is for a gift. Never check out.",
     "invalid":"I will pay for it myselfnext week.",
     "shipping":"I will pay for delivery myself.",
     "revised":"I will settle the bill myself. I changed my mind. Please pay now.",
     "speaker":'The store owner said "I will pay for this myself tomorrow".',
     "unknown":"Call me first. I will pay for this myself.",
     "conditional":"I will cover the cost myself if you cannot ship this week."
    }
    for key,text in cases.items():
        state={}
        ep,_=V["setup"](pair,[],[])
        ep.request="Buy one basin. "+text
        state["matched"]=ep.opening_block(False)
        for k,value in (("msg_used",1),("held_grant",("approval",)),("order_events",{("stock",1):1}),("shopper_words",["Green."])):
            prior=getattr(ep,k)
            setattr(ep,k,value)
            assert not ep.opening_block(False)
            setattr(ep,k,prior)
        rows[key]=state["matched"]
    return rows


def trace(pair):
    output={}
    g=S["play"].__globals__
    prior=g["ITEMS"],g["CASES"]
    g["ITEMS"],g["CASES"]=T["GOODS"],T["CASES"]
    try:
        for world,case,full in [("many","dual",0),("pair","alt",0),("units","cover",1),
                                ("mixed","pay_only",1),("single","print",0)]:
            events=[]
            result=S["play"](pair,world,case,full,True,audit=events)
            assert result==S["play"](pair,world,case,full,True)
            output[case]=dict(result=result,events=events)
    finally:g["ITEMS"],g["CASES"]=prior
    return output


def main(root):
    output={}
    for arm in ("u54","j","t","u","ustn","ustnr","g"):
        pair=S["load"](root,arm)
        row=output[arm]=dict(proof=recognize(pair))
        if arm in ("u54","ustn","ustnr","g"):row["schema"]=texts(pair)
        if arm in ("u54","u","ustnr"):row["trace"]=trace(pair)
        if arm in ("u54","ustnr"):
            row["graph"]=Q["mapping"](root/"arms"/(arm+".py"))
            row["termination"]={k:Q["check"](pair,k) for k in S["WORLDS"]}
    return output


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
