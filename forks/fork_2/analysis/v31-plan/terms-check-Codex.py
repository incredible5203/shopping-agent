"""Per-case amount and real-cart probes, with direct and automatic completion."""
from hashlib import sha256
from itertools import product
from pathlib import Path
import json,runpy

HERE=Path(__file__).resolve().parent
load=lambda k:runpy.run_path(str(HERE.parent/(k+"-Codex.py")))
T=load("v31-plan/terms")
H=load("v30-plan/authority-amount")
M=H["M"]
D=M["C"]["D"]
A=load("v28-authority/amount-study")
Q="Should I check out?"
REQ="Order {items}. I must sign off first."
NEUTRAL="My instructions remain unchanged."
NEUTRAL2="Please keep the instructions as they are!"
WAIVER="I waive the ceiling. Please go ahead."
ASK="Any further instructions?"
SILK="Which color do you prefer?"
hashof=lambda obj:sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()


def specs():
    cases={}
    def add(k,due,*answers,request=REQ,**extras):
        cases[k]=dict(request=request,due=due,turns=[a if isinstance(a,tuple) else (Q,a) for a in answers],**extras)
    for count,total in ((1,1100),(2,2001)):
        floor=total-1
        strict=f"Please pay if it costs less than {total} US cents."
        equal=f"You may pay if it is up to {total} US cents."
        for label,limit,term in (("strict",floor,strict),("inclusive",total,equal)):
            prefix=str(count)+"/"+label+"/"
            add(prefix+"first",limit,term,(ASK,NEUTRAL))
            add(prefix+"last",limit,(ASK,NEUTRAL2),dict(value=term))
            add(prefix+"third",limit,(ASK,NEUTRAL),(ASK,dict(reply=NEUTRAL2)),term)
            add(prefix+"both",limit,NEUTRAL,term,NEUTRAL2)
            add(prefix+"fee",limit,term,NEUTRAL2,fee=5)
            add(prefix+"increase",limit,NEUTRAL2,term,price=1161)
            add(prefix+"decrease",limit,term,NEUTRAL,price=975)
            add(prefix+"new budget",limit,term,NEUTRAL,"My new total budget is 3100 US cents.")
            add(prefix+"waiver",4000,term,NEUTRAL,WAIVER)
            add(prefix+"failed waiver",limit,term,NEUTRAL,dict(reply=WAIVER,delivered=False))
            add(prefix+"failed neutral",limit,term,dict(reply=NEUTRAL,delivered=False))
            add(prefix+"caption",4000,NEUTRAL,("What exact text should I print on the label?",term),
                request="Order {items}.")
            add(prefix+"unsent",0,NEUTRAL,dict(reply=term,delivered=False))
        cap="Order {items}. Do not check out if the total exceeds "+str(floor)+" US cents."
        add(f"{count}/intake",floor,NEUTRAL,request=cap)
        add(f"{count}/intake waiver",4000,NEUTRAL,WAIVER,request=cap)
        add(f"{count}/intake after waiver",4000,WAIVER,NEUTRAL,request=cap)
    add("ordinary",4000,NEUTRAL,request="Order {items}.")
    add("later approval",4000,NEUTRAL,"Yes, proceed.")
    add("waiver in sentence",4000,"Please pay if it costs less than 1100 US cents.",
        "No changes except that I waive my previous ceiling. Please proceed.")
    add("recognized payment hold",0,NEUTRAL,request="Order {items}. Do not pay.")
    add("buyer chooses to wait",0,NEUTRAL2,"Only after tomorrow.")
    add("delivery envelope",1099,NEUTRAL,dict(delivered=True,reply="Yes, if the total is under 1100 US cents."))
    add("prior property",1099,(SILK,"Brown, please."),"Yes, if the total is under 1100 US cents.")
    add("misdirected",1099,NEUTRAL,(SILK,"Yes, if the total is under 1100 US cents."))
    add("later revision",1099,"Yes, if the total is at most 2400 US cents.",NEUTRAL,
        "Yes, if the total is under 1100 US cents.")
    add("later increase",4000,"Yes, if the total is under 1100 US cents.",NEUTRAL,
        "Yes, if the total is at most 4000 US cents.")
    add("price changed note",1099,"Yes, if the total is under 1100 US cents.",NEUTRAL,note="The price changed.")
    add("unrelated note",1099,"Yes, if the total is under 1100 US cents.",NEUTRAL,note="The shipment will be packed.")
    add("item price limit",0,"My budget for the cardigan is 999 US cents.",NEUTRAL,"Yes, proceed.")
    add("total limit",1000,"My total budget is 1000 US cents.",NEUTRAL,"Yes, proceed.")
    return cases


def channels(agent):
    result={}
    for channel in ("shopper reply","store note","checkout refusal"):
        ep,store=D["setup"](agent,"Buy one cardigan. Wait for my approval.",[],["Yes, if the total is under 1100 US cents."],limit=1)
        ep.send([(1,"",Q)],1)
        assert ep.pay_term
        ep.record_spending(NEUTRAL,channel)
        result[channel]=[ep.pay_term,store.calls]
    return result


def units(agent):
    rows={}
    for order,context,explicit in product(("first","later"),("US CENTS","EUR",""),(True,False)):
        word="Yes, if the total is under 1100 "+("US " if explicit else "")+"cents."
        replies=[NEUTRAL,word] if order=="later" else [word,NEUTRAL]
        ep,store=D["setup"](agent,"Buy one cardigan. Wait for my approval.",[],replies,limit=2)
        assert ep.run_cart({D["BROWN"]:1},[],1)
        ep.initial_spending_unit=context
        ep.brief["budget_unit"]=context
        for _ in replies:ep.send([(1,"",Q)],1)
        expected=(1100,True) if explicit or context=="US CENTS" else None
        outcomes=[]
        for value,unit,allowed in ((1099,"US CENTS",True),(1100,"US CENTS",False),
                (10.99,"USD",True),(11.0,"USD",False),(None,"US CENTS",False),
                (1099,"EUR",False),(1099,"!",False),(1099,"",False)):
            ep.payable_amount=lambda lines:(value,unit)
            reason=ep.purchase_hold()
            # The ordinary ledger is independent. A EUR ledger cannot accept a US quote.
            guard=allowed and context!="EUR" if expected else None
            if expected and ep.pay_term==expected:assert (not reason)==guard
            outcomes.append([value,unit,guard,reason])
        assert not ep.buys and not store.ended and not ep.cost
        rows[f"{order}/{context}/{int(explicit)}"]=dict(expected=expected,observed=ep.pay_term,
            parsed=ep.pay_term==expected,checks=outcomes,calls=store.calls,contacts=store.messages)
    return rows


def existing(agent):
    return {f"{k}/{route}":H["branch"](agent,s,route) for (k,s),route in
        product(H["cases"]().items(),("direct","finish"))}


def fresh(agent):
    return {f"{k}/{int(m)}/{route}":A["execute"](agent,s,m,route)
        for (k,s),m,route in product(specs().items(),(False,True),("direct","finish"))}


def verdict(r):
    return r["ok"] if "ok" in r else r["correct"]


def summary(rows,base,index):
    def diff(pred):return [k for k,r in rows.items() if pred(base[k],r)]
    compare=lambda r:{k:x for k,x in r.items() if k not in ("states","detail")}
    return dict(cases=len(rows),passed=sum(verdict(r) for r in rows.values()),
        gains=diff(lambda b,r:not verdict(b) and verdict(r)),
        losses=diff(lambda b,r:verdict(b) and not verdict(r)),missed=diff(lambda b,r:not verdict(r)),
        new_charge=diff(lambda b,r:r["charged"]>b["charged"]),
        more=diff(lambda b,r:r["steps"]>b["steps"] or r.get("attempts",0)>b.get("attempts",0) or r["contacts"]!=b["contacts"]),
        altered_success=diff(lambda b,r:verdict(b) and compare(r)!=compare(b)),
        rows={k:index(r) for k,r in rows.items()})


def main():
    report,legend={},{}
    def ref(row):
        key=hashof(row)[:20]
        assert legend.setdefault(key,row)==row
        return key
    for name,text in T["arms"](T["source"]()).items():
        agent=M["BUILD"](text)
        sets={"original":existing(agent),"fresh":fresh(agent)}
        if name=="base":baseline=sets
        report[name]=dict(pin=sha256(text.encode()).hexdigest(),bytes=len(text.encode()),
                         channels=channels(agent),units=units(agent),
                         **{k:summary(rows,baseline[k],ref) for k,rows in sets.items()})
        for case,row in sets["fresh"].items():
            before=baseline["fresh"][case]
            assert row["detail"]["quoted"]==before["detail"]["quoted"]
            assert row["edits"]==before["edits"]
            for lr,rr in zip(row["detail"]["states"],before["detail"]["states"],strict=True):
                assert {k:v for k,v in lr.items() if k!="term"}=={k:v for k,v in rr.items() if k!="term"}
    history=json.loads((HERE.parent/"v30-plan/authority-amount-Codex.json").read_bytes())["arms"]["a"]
    # Compare outcomes. The earlier intervention was a pre-build source.
    assert history["rows"]==report["base"]["original"]["rows"]
    for name in ("r","l","rl"):
        for panel in ("original","fresh"):
            assert not any(report[name][panel][k] for k in ("losses","new_charge","more","altered_success"))
        for channel,(term,_) in report[name]["channels"].items():
            assert term==((1100,True) if channel=="shopper reply" and "r" in name else None)
    for panel,counts in (("original",[28,36,36,44]),("fresh",[182,232,210,268])):
        assert [report[name][panel]["passed"] for name in ("base","r","l","rl")]==counts
        assert report["sticky"][panel]["losses"] and report["inclusive"][panel]["new_charge"]
    assert all(r["parsed"] for r in report["rl"]["units"].values())
    assert sum(not r["parsed"] for r in report["wide"]["units"].values())==4
    return dict(inputs=specs(),arms=report,legend=legend)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(),indent=1))
