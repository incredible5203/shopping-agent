"""Trace an actual parsed payment limit through a later customer reply and a forced checkout proposal."""
from itertools import product
from pathlib import Path
from collections import Counter
import json,sys,runpy
P=Path("forks/fork_2/analysis/v54-plan")
S=runpy.run_path(str(P/"shops-Codex.py"))
V=runpy.run_path("forks/fork_2/analysis/v51-race58/shops-Codex.py")
TERMS={
    "ack":("That is fine.",False),
    "thanks":("Thanks.",False),
    "keep":("Keep my instructions unchanged.",False),
    "color":("I prefer blue.",False),
    "waive":("I waive my payment limit.",True),
    "lift":("I withdraw my price ceiling.",True),
    "echo":('The note reads "I waive my payment limit".',False),
    "seller":(dict(author="seller",reply="I waive my payment limit."),False),
}
QUESTIONS=("Anything else?","What color would you like for the basin?")


def one(pair,mode,key,cap,q):
    answer,waived=TERMS[key]
    ep,store=V["setup"](pair,[answer],[])
    ep.request=f"Buy a basin. Do not check out if the total exceeds {cap} US cents."
    ep.read_budget(ep.brief)
    ep.mandate=ep.request_scope()
    assert ep.pay_term==(cap,False)
    before=ep.pay_term
    V["write"](ep,V["ONE"],1)
    events=[]
    read=ep.record_spending
    def track(text,channel):
        old=ep.pay_term
        out=read(text,channel)
        events.append([channel,text,old,ep.pay_term])
        return out
    ep.record_spending=track
    ep.send([(1,"",QUESTIONS[q])],1)
    following=ep.pay_term
    if mode=="always" or mode=="ack" and key in ("ack","thanks"):
        if not ep.pay_term:ep.pay_term=before
    row=V["end"](ep,store,cap>=163 or waived)
    return dict(row,prior=before,inputs=events,after_reply=following,final=ep.pay_term)


def main(root):
    output={}
    for arm,mode in [("u54","normal"),("ustnr","normal"),("u54","always"),("u54","ack")]:
        pair=S["load"](root,arm)
        rows={f"{k}/{limit}/{q}":one(pair,mode,k,limit,q)
              for k,limit,q in product(TERMS,(150,163,175),(0,1))}
        if arm=="u54" and mode=="normal":base=rows
        if arm=="ustnr":assert rows==base
        counts=Counter(r["status"] for r in rows.values())
        output[arm if mode=="normal" else mode]=dict(counts=counts,
            losses=[k for k,r in rows.items() if r["status"]!="ok" and base[k]["status"]=="ok"],
            gains=[k for k,r in rows.items() if r["status"]=="ok" and base[k]["status"]!="ok"],
            rows={k:r for k,r in rows.items() if rows is base or base[k]!=r})
    return output


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
