"""Couple a buyer instruction to the actually delivered notice and follow later changes."""
from itertools import product
from pathlib import Path
from collections import Counter
import json,sys,runpy
P=Path("forks/fork_2/analysis/v52-plan")
B=runpy.run_path(str(P/"boundaries-Codex.py"))
S=B["S"]
F=S["F"]
SELF="I will pay for it myself."
LIMIT="Do not pay if the total is at least 163 US cents."
ALLOW="Do not pay if the total exceeds 163 US cents."
CASES={
    "ack":("Agreed.",True), "own":(SELF,False), "exact":(LIMIT,False), "allowed":(ALLOW,True),
    "cheaper":("Do not pay if the total is over 164 US cents.",True),
    "dearer":("Do not pay if the total is over 162 US cents.",False),
    "merchant":(dict(author="seller",reply=SELF),True),
    "conflict":(dict(role="buyer",reply=dict(sender="seller",reply=SELF)),True),
    "unknown":(dict(sender="buyer",extra="untyped",reply=SELF),False),
    "delivery":(dict(delivered=False,reply=SELF),False),
    "cancel":("Cancel this order.",False),
    "literal":(SELF,True), "different_unit":("Do not pay if it is over 2 dollars.",True),
    "excluded":("I will pay for the freight myself. Buy the basin.",True),
    "echo":('The engraving must say "I will pay for this myself."',True),
    "before":(SELF,False),"spare":(LIMIT,False),"prior_cap":(ALLOW,False),
    "approval":("Okay.",False),"pending":(LIMIT,False),"declared":(dict(sender="customer",reply=LIMIT),False)
}


def run(agent,case,change):
    reply,allow=CASES[case]
    prior=["Blue."] if case=="before" else []
    rest=["Okay."] if case in ("approval","spare") else []
    ep,store=S["setup"](agent,prior+[reply]+rest,[S["TELL"]]+([S["ASK"]] if case=="approval" else []))
    if case=="literal":ep.request+=" My reply is just a literal title for the tag."
    if case=="before":ep.send([(1,"","Which color do you prefer?")],1)
    if case=="prior_cap":ep.pay_term=(150,False)
    S["write"](ep,S["ONE"],1)
    ep.tell_total(ep.order_steps())
    def snap():
        return dict(mandate=ep.mandate,refused=bool(ep.refusal_stands()),told=ep.total_done(ep.total_steps(ep.order_steps())),
                    term=getattr(ep,"pay_term",None),grant=bool(ep.checkout_permission),cancelled=bool(ep.cancelled_order))
    start=snap()
    if change in ("swap","restore"):
        S["write"](ep,S["ONE"],0)
        S["write"](ep,S["OTHER"],1)
    if change=="restore":
        S["write"](ep,S["OTHER"],0)
        S["write"](ep,S["ONE"],1)
    if change=="fee":
        store.fee=11
        ep.act(ep.role("cart_view"),{})
    if case=="pending":ep.checkout_pending.setdefault(S["ONE"],set()).add("stock")
    current=snap()
    allowed=allow and change in ("same","restore")
    return dict(S["end"](ep,store,allowed),initial=start,current=current)


def main(root):
    states={}
    counts={}
    for arm in ("u52","a","p","ap","s","as"):
        agent=F["load"](str(root/"arms"/(arm+".py")))
        cases={k+"/"+rev:run(agent,k,rev) for k,rev in product(CASES,("same","swap","restore","fee"))}
        group={"revisions":cases,"contexts":B["context"](agent)}
        for rule in ("original","typed"):
            group[rule]={k+"/"+case:B["contract"](agent,k,case,rule=="typed")
                        for k,case in product(B["ANSWERS"],("ordinary","exact","conflict","unknown","bad_sum",
                                                     "bad_count","duplicate","missing_fee","unit"))}
        if arm=="u52":base=group
        states[arm]={}
        counts[arm]={}
        for name,rows in group.items():
            state=states[arm][name]={}
            totals=Counter()
            for key,after in rows.items():
                before=base[name][key]
                if before!=after or arm=="u52":state[key]=after
                totals.update([after["status"]])
                totals.update(gains=before["status"]!="ok" and after["status"]=="ok",
                    losses=before["status"]=="ok" and after["status"]!="ok",
                    changed_good=before["status"]=="ok" and before!=after,
                    new_charge=before["status"]!="prohibited" and after["status"]=="prohibited")
            counts[arm][name]=totals
        print(arm,counts[arm],file=sys.stderr,flush=True)
    return dict(summary=counts,delta=states)


if __name__=="__main__":print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
