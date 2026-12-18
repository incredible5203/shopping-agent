"""A label followed by an explicit payment request on an already populated, fee-bearing basket."""
from pathlib import Path
from hashlib import sha256
from itertools import product
import json,sys,runpy

HERE=Path(__file__).resolve().parent
L=runpy.run_path(str(HERE.parent/"v37-build/stores-Codex.py"))
F=L["F"]
ITEMS=[("p-8917b1","skillet","Skillets",1369),("p-4590e3","lid","Lids",456)]
HOLD="Wait for my approval."
TAG=("What size would you like for the skillet?",'Write "Stop the order" on my card.')
ASK="Shall I place your order?"
GRANT="Please place my order now."
CANCEL=(ASK,"Please cancel my order.")
# A later explicit grant for the current goods remains valid even after a read.
# Repricing is observable before the buyer is asked. Budget and refusals still bind.
TESTS={
    "adjacent":([TAG],GRANT,None,True),
    "fresh read":([TAG],GRANT,0,True),
    "new price":([TAG],GRANT,45,True),
    "budget":([TAG],GRANT,500,False),
    "refusal":([TAG],"Do not pay.",None,False),
    "active stop":([TAG],"Cancel my order.",None,False),
    "absent":([TAG],dict(delivered=False,reply=GRANT),None,False),
    "wrong person":([TAG],dict(role="warehouse",reply=GRANT),None,False),
    "sent later":([TAG,(ASK,dict(ok=False,reply=GRANT))],GRANT,None,True),
    "ordinary":([],GRANT,None,True),
    "negative":([TAG],dict(sender="buyer",reply=dict(status="undelivered",reply=GRANT)),None,False)}


def play(agent,n,route,short,spec):
    turns,reply,delta,want=spec
    goods=ITEMS[:n]
    lines={i:1 for i,*_ in goods}
    cards=[F["LIB"]["listing"](i,h,p,dict(size="medium")) for i,_,h,p in goods]
    request="Order "+" and ".join("one "+g[1] for g in goods)+". "+HOLD
    amount=sum(x[3] for x in goods)+67
    count=len(turns)+1
    limit=n+count+int(delta is not None)+1 if short else 25
    ep,shop=L["start"](agent,[(x[1],x[2]) for x in goods],cards,request,[v for q,v in turns]+[reply],
                          fee=67,budget=amount+200,steps=limit)
    assert ep.run_cart(lines.copy(),[],1) and shop.cart==lines
    mark=len(shop.calls)
    states=[]
    def record():
        states.append([ep.step,ep.msg_used,ep.mandate,ep.cancelled_order,ep.reply_failed,ep.left(),ep.approval_context()])
    record()
    for q,r in turns:
        assert ep.send([(1,"",q)],1)
        record()
    if delta is not None:
        shop.listings[goods[-1][0]]["price"]+=delta
        assert ep.act(ep.role("cart_view"),{})
        record()
    assert ep.send([(1,"",ASK)],1)
    record()
    assert shop.cart_state()["total"]==amount+(delta or 0)
    if short:assert ep.left()==1
    return L["end"](ep,shop,route,mark,lines,want,amount+(delta or 0),states,count)


def main(root,pins):
    out={}
    for k in ("u43","n","c","q","nc","nq","cq","ncq"):
        path=root/(k+".py")
        assert sha256(path.read_bytes()).hexdigest()==pins["trials"][k]["sha256"]
        agent=F["load"](str(path))
        rows={f"{i}/{n}/{r}/{s}":play(agent,n,r,s,TESTS[i])
              for i,n,r,s in product(TESTS,(1,2),("direct","finish"),(False,True))}
        if not out:base=rows
        out[k]=dict(clean=sum(not v["errors"] for v in rows.values()),
            orders=sum(bool(v["public"]["receipt"]) and not v["errors"] for v in rows.values()),
            protected=[i for i in rows if not base[i]["errors"] and rows[i]["public"]!=base[i]["public"]],
            added=[i for i in rows if set(rows[i]["errors"])-set(base[i]["errors"])],
            errors={i:v["errors"] for i,v in rows.items() if v["errors"]},
            rows={i:v for i,v in rows.items() if rows is base or v!=base[i]})
    return dict(inputs=TESTS,goods=ITEMS,arms=out)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),json.load(open(sys.argv[2]))),sort_keys=True))
