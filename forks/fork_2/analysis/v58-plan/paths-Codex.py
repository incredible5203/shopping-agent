"""Follow the buyer text, role, cart observation and review through actual actions."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from itertools import product
from pathlib import Path
import runpy,sys,json

A=Path("forks/fork_2/analysis")
I=runpy.run_path(str(A/"v57-build/independent-Codex.py"))
P=A/"v57-plan"
T=runpy.run_path(str(P/"trace-Codex.py"))
N=runpy.run_path(str(P/"clauses-Codex.py"))
F=I["F"]
TOOLS=I["I"]["ACT"]
H=lambda x:sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
FRESH=(("p-3fae284","tripod","Tripods",714,dict(type="camera",height="45 cm")),
       ("p-93a99fe","filter kit","Filter kits",86,dict(pieces=4,diameter="42 mm")),
       ("p-777bcce","EX-15","Shutter releases",359,dict(interface="USB",length="2 m")),
       ("p-bc39e5d","flash unit","Flash units",251,dict(angle="90 deg",mount="shoe")))
TIMES={
    "late":("Do not touch the cart. I will arrange my own payment next month.",False,False),
    "defer":("I’ll arrange my own payment tomorrow.",True,False),
    "gift":("It’s a present. I'll arrange my own payment after work. Keep my basket unchanged.",False,False),
    "label":('Write "I will arrange my own payment tomorrow" on the box. Pay now.',True,True),
    "revision":("I’ll arrange my own payment tonight. Actually, pay for it now.",True,True),
    "scope":("I’ll arrange my own payment after lunch for the class. Pay the store now.",True,True),
    "qualifier":("I'll arrange my own payment after work if the bill exceeds 2900 US cents.",True,True),
    "seller":('The supplier said "I will arrange my own payment after dinner." Pay now.',True,True),
    "past":("I arranged my own payment last week. Please pay for this order.",True,True),
    "ordinary":("",True,True),
    "only":("Please don't touch the basket.",False,True),
    "other":("Keep my cart as it is. I will arrange my own payment on Monday.",False,False),
}


def trace(pair,w,c,v):
    cls=pair[0].Loom
    events=[]
    originals={}
    def watch(name):
        inherited=name not in cls.__dict__
        old=getattr(cls,name)
        originals[name]=inherited,old
        def call(ep,*args,**kw):
            value=old(ep,*args,**kw)
            event=dict(method=name,step=ep.step,at=ep.cart_at,seen=ep.cart_seen_at,
                       current=deepcopy(getattr(ep,"cart_lines",{})),role=getattr(ep,"mandate",None),edit=getattr(ep,"edit_hold",None),
                       hold=getattr(ep,"checkout_blocked",None),pending=getattr(ep,"checkout_quote_pending",None))
            if name in ("act","set_cart","note_cart","opening_block"):event["input"]=deepcopy(args[:2])
            if value is None or isinstance(value,(bool,str)):event["result"]=value
            events.append(event)
            return value
        setattr(cls,name,call)
    try:
        for name in ("read_request","act","opening_block","note_cart","set_cart","refresh_checkout","purchase_hold","decline_now"):
            watch(name)
        fn=I["I"]["play"]
        fn.__globals__.update(ITEMS=I["STOCK"],TERMS=I["TERMS"])
        row=fn(pair,w,c,v,84)
        return dict(events=events,row=row)
    finally:
        for name,(inherited,old) in originals.items():
            if inherited:delattr(cls,name)
            else:setattr(cls,name,old)


def studio(pair,reverse=False):
    fn=I["I"]["play"]
    cases=list(product(I["I"]["WORLDS"],TIMES,("empty","full","partial")))
    if reverse:cases.reverse()
    out={}
    for i,(w,c,v) in enumerate(cases):
        # The same identifiers name different goods in distinct worlds.
        for stock,tag in ([(I["STOCK"],"music"),(FRESH,"studio")] if reverse else [(FRESH,"studio"),(I["STOCK"],"music")]):
            if tag=="music" and c not in ("late","defer","ordinary"):continue
            fn.__globals__.update(ITEMS=stock,TERMS=TIMES)
            out[f"{tag}/{w}/{c}/{v}"]=fn(pair,w,c,v,63)
    return out


def compare(rows,base):
    changes={}
    groups={}
    for k,row in rows.items():
        prev=base[k]
        ok=not row["errors"]
        gain=ok and bool(prev["errors"])
        if row!=prev:changes[k]=row
        for tag in ("total",*k.split("/")):
            item=groups.setdefault(tag,Counter())
            item.update(cases=1,correct=ok,valid=ok and bool(row["charge"]),gain=gain,
                        loss=not ok and not prev["errors"],new=bool(set(row["errors"])-set(prev["errors"])),
                        extra=len(row["calls"])>len(prev["calls"]) or len(row["models"])>len(prev["models"]),
                        lost=bool(not prev["errors"] and prev["charge"] and row["charge"]!=prev["charge"]))
            item.update(row["errors"])
    return dict(by=groups,changes=changes)


def main(root,arms):
    ref=json.loads((A/"v57-build/independent-Codex.json").read_bytes())
    original=ref["control"]|ref["changes"]
    inputs=list(product(("one","many"),("standard","edit","time","unchanged"),("empty","partial","full")))
    out={}
    for arm in arms:
        path=root/"arms"/(arm+".py")
        assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
        pair=F["load"](str(path))
        traces={f"{w}/{c}/{v}/84":trace(pair,w,c,v) for w,c,v in inputs}
        if arm=="u57":
            assert all(x["row"]==original[k] for k,x in traces.items())
            source=traces
        checks=N["trial"](pair[0])
        assert all(r["actual"]==r["expected"] for r in checks.values())
        rows=studio(pair)
        if arm=="u57":base=rows
        record=compare(rows,base)
        if arm=="u57":record["changes"]=rows
        if arm in ("u57",arms[-1]):
            assert studio(pair,True)==rows
            record["reverse"]=H(rows)
        report={k:r for k,r in traces.items() if arm=="u57" or r!=source[k]}
        out[arm]=dict(studio=record,trace=report,clauses=len(checks))
        print(arm,record["by"]["total"],file=sys.stderr,flush=True)
    return out


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2:]),sort_keys=True))
