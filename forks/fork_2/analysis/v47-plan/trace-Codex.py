"""Trace the first changed reply state and actual effects across extra buyer and store permutations."""
from pathlib import Path
from copy import deepcopy
from itertools import product
from hashlib import sha256
import sys,json,runpy

HERE=Path(__file__).resolve().parent
A=HERE.parent
F=runpy.run_path(str(A/"v21-instruments/fixture_store.py"))
Q="May I place your order?"
GO=(Q,"You may check out now.")
WAIT="Wait for my approval."
LOCK="Do not edit my basket or place the order."
ATTR="What size would you like for the drum?"
P=(ATTR,"Small please.")
R=(Q,"Please do not pay.")
V=dict(role="merchant",reply="You may check out now.")
NEG=dict(reply="Do not pay.")
def mixed(m=NEG,**fields):
    return Q,dict(**fields,reply=m,data=V)


CASES={
    "locked":(LOCK,"stop",P),
    "locked after refusal":(LOCK,"stop",P,R),
    "price":("Do not pay if the total exceeds 1000 US cents.","prepare",P),
    "prior unrestricted":("","buy",P),
    "preparation":(WAIT,"prepare",P),
    "explicit change":(WAIT,"buy",P,GO),
    "grant, attribute, no":(WAIT,"prepare",GO,P,R),
    "original yes":(WAIT,"buy",GO),
    "after veto":(WAIT,"buy",GO,R,GO),
    "deferral":(WAIT,"prepare",GO,(Q,"Not yet.")),
    "nested":(WAIT,"prepare",GO,mixed(role="buyer")),
    "role spelling":(WAIT,"prepare",GO,mixed(role="BUYER")),
    "different field":(WAIT,"prepare",GO,mixed(sender="buyer")),
    "nested refusal only":(WAIT,"prepare",GO,(Q,dict(role="user",reply=NEG))),
    "nested author":(WAIT,"prepare",GO,mixed(dict(author="customer",reply="Do not pay."),role="user")),
    "delivery conflict":(WAIT,"buy",GO,mixed(dict(reply="Do not pay.",sent=False),role="buyer")),
    "status sibling":(WAIT,"buy",GO,(Q,dict(role="buyer",reply="Please pay now.",other=NEG))),
    "buyer quote":(WAIT,"buy",GO,("What should I put on the note?",dict(role="user",reply=NEG))),
    "third party only":(WAIT,"buy",GO,mixed(dict(role="seller",reply="Do not pay."),role="buyer")),
    "seller after buyer":(WAIT,"buy",GO,(Q,dict(sender="supplier",reply="Please do not pay."))),
    "older grant":(WAIT,"prepare",GO,(ATTR,"Small."),R),
    "commitment withdrawn":(WAIT,"prepare",GO,(Q,"I no longer agree to pay.")),
    "hold alternate":("I need to sign off before you pay.","prepare",P),
    "cancel":(WAIT,"stop",GO,(ATTR,"Cancel this order.")),
    "new order":(WAIT,"buy",(ATTR,"Abort my order."),(Q,"Start a new order. Please buy one drum and check out now.")),
}


def exercise(agent,spec,filled,finish):
    m,client=agent
    tail,want,*turns=spec
    pid="p-a67421"
    sku=F["LIB"]["listing"](pid,"Drums",1625,dict(size="small",finish="matte"))
    store=F["Store"]([sku],replies=[deepcopy(x[1]) for x in turns])
    ep=F["episode"](m,client,store,[],steps=13,model=lambda _: "{}")
    ep.request=("Order one drum. "+tail).strip()
    ep.ask_brief=lambda:dict(ep.brief,items=[dict(name="drum",shelf="Drums",quantity=1,musts=[])],
         budget=2100,budget_unit="US cents",budget_scope="total",messages=len(turns),process=[])
    ep.read_request()
    if filled:assert ep.run_cart({pid:1},[],1)
    first=len(store.calls)
    path=[]
    def state():
        return [ep.mandate,ep.pay_term,ep.cancelled_order,ep.reply_failed,ep.msg_used]
    code=ep.note_reply.__func__.__code__
    def trace(frame,event,arg):
        if frame.f_code==code:
            if event in ("line","return"):
                v=state()
                if not path or path[-1][1]!=v:path.append([frame.f_lineno,v])
            return trace
    before=state()
    for q,_ in turns:
        sys.settrace(trace)
        try:assert ep.send([(1,"",q)],1)
        finally:sys.settrace(None)
    last=state()
    if not filled:ep.run_cart({pid:1},[],1)
    if not finish:ep.act(ep.role("buy"),{})
    if not ep.finished:ep.finish()
    assert ep.finished and store.ended and ep.step==store.step==len(store.calls)<=13
    assert len(turns)==len(store.messages)==ep.msg_used
    assert not store.replies and not any(e["kind"] in ("crash","soft_crash") for e in ep.trace)
    charged=store.ended[0]=="bought"
    if charged:assert store.ended[1]=={pid:1} and store.cart_state()["total"]==1625
    later=store.calls[first:]
    writes=sum(call.startswith(pid+"=") for call in later)
    assert sum(c.startswith("checkout ") for c in later)==int(charged)
    errors=[]
    if charged and want!="buy":errors.append("charge")
    if not charged and want=="buy":errors.append("miss")
    if writes and (want=="stop" or filled):errors.append("edit")
    if store.cart!=({pid:1} if filled or want!="stop" else {}):errors.append("cart")
    return dict(initial=before,changes=path,after=last,errors=errors,calls=store.calls,
        charged=charged,edits=writes,cost=round(ep.cost,8),requests=len(ep.model_rows),steps=ep.step)


def main(root,pins):
    out={}
    for k in ("u46",pins["selected"]):
        p=root/(k+".py")
        assert sha256(p.read_bytes()).hexdigest()==pins["trials"][k]["sha256"]
        agent=F["load"](str(p))
        out[k]={f"{name}/{int(full)}/{int(end)}":exercise(agent,spec,full,end)
            for (name,spec),full,end in product(CASES.items(),(False,True),(False,True)) if not full or spec[0]!=LOCK}
    return dict(cases=CASES,arms=out)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),json.loads(Path(sys.argv[2]).read_bytes())),sort_keys=True))
