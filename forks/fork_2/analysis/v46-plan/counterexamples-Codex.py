"""Test mixed metadata, statements after approval and conflicts on originally authorized carts."""
from pathlib import Path
from hashlib import sha256
from itertools import product
import sys,json,runpy

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE.parent/"v44-plan/strict-Codex.py"))
F,L=S["F"],S["L"]
T=runpy.run_path(str(HERE.parent/"v45-build/independent-Codex.py"))
U=runpy.run_path(str(HERE/"unseen-Codex.py"))
Q,P,H,LK,G,TAG=(U[k] for k in ("Q","P","H","L","G","TAG"))
YES="Please check out now."
ENV=dict(sender="customer",reply=dict(role="buyer",reply=YES))
M=dict(role="merchant",reply=YES)
D=dict(role="customer",reply="Do not pay.")
CASES={
    "buyer plus status":(H,"buy",(Q,dict(**ENV,metadata=dict(sender="vendor",status="store is open")))),
    "buyer plus route":(H,"buy",(Q,dict(**ENV,shipping=dict(role="delivery service",reference=3)))),
    "buyer plus title":(H,"buy",(Q,dict(**ENV,product=dict(role="merchant",title="Small stone planter")))),
    "buyer plus note":(H,"buy",(Q,dict(role="buyer",reply=YES,metadata=dict(sender="vendor",note="No stock")))),
    "buyer plus old":(H,"buy",(Q,dict(sender="buyer",reply=YES,history=[M]))),
    "failure note":(H,"buy",(Q,dict(**ENV,tracking=dict(success=False,description="no sender given")))),
    "wrong branch":(H,"prepare",(Q,dict(sender="user",reply=dict(reply="No."),data=M))),
    "third party":(H,"prepare",(Q,dict(sender="broker",reply="Yes."))),
    "denied payload":(LK,"stop",(Q,dict(sender="customer",payload=dict(delivered=False,reply=YES)))),
    "bare field":(LK,"stop",(Q,dict(author="merchant",reply="Sure."))),
    "short denied":(H,"prepare",(Q,dict(sender="buyer",payload=dict(role="vendor",text="Yes.")))),
    "real refusal":(H,"prepare",G,(Q,dict(reply="Do not pay.",data=M))),
    "earlier and conflict":(H,"prepare",G,(Q,dict(sender="buyer",reply=D,data=M))),
    "abort in text":(H,"prepare",(P,"Print 'Cancel the order' on the card.")),
    "delivery phrase":(H,"prepare",(P,'Write "Please cancel my order" on my label.')),
    "print then buy":(H,"buy",TAG,G),
    "earlier revoked":(H,"stop",G,(P,'Write "Green" on the card. Cancel my order.')),
    "comma":(H,"stop",(P,"Engrave 'Open' on my tag, then cancel the purchase.")),
    "plain cancellation":(H,"stop",(P,"Please cancel my order.")),
    "negative request":(H,"buy",(P,'Write "Green" on the card. Do not cancel my order.'),G),
    "own payment":(H,"prepare",(P,"I like alabaster. I will pay myself.")),
    "payment only":(H,"prepare",(P,"I withdraw my approval.")),
    "label after cancellation":(LK,"stop",(P,'Please cancel my order. Print "Done" on the label.'),TAG,(Q,"Yes.")),
    "replacement":(H,"buy",(P,'Print "Ready" on my tag. Cancel my order.'),TAG,(Q,"Please prepare my basket and place my order now.")),
}


def data():
    d=U["inputs"]()
    items=d["products"]
    cases={}
    for n in (1,2):
        for k,(scope,outcome,*turns) in CASES.items():
            cases[f"{n}/{k}"]=dict(request="Order one planter"+(" and one saucer" if n==2 else "")+". "+scope,
                turns=turns,want=outcome,fee=27,pair=n==2,due=27+sum(g[-1] for g in items[:n]))
    return dict(products=items,inputs=cases)


def run(root,manifest,names):
    inp=data()
    S["run"].__globals__["data"]=inp
    out={}
    for k in names:
        path=root/(k+".py")
        assert sha256(path.read_bytes()).hexdigest()==manifest["trials"][k]["sha256"]
        rows=S["run"](path)
        if not out:base=rows
        out[k]=dict(**T["compare"]("pre",rows,base),rows={i:r for i,r in rows.items() if not out or r!=base[i]})
    return dict(**inp,arms=out)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(run(Path(sys.argv[1]),json.loads(Path(sys.argv[2]).read_bytes()),sys.argv[3:]),sort_keys=True))
