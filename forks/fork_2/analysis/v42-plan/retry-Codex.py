"""Exercise the actual approval retry loop with a spare contact and a tight horizon."""
from pathlib import Path
from hashlib import sha256
from copy import deepcopy
from itertools import product
import sys,json,runpy

HERE=Path(__file__).resolve().parent
F=runpy.run_path(str(HERE.parent/"v21-instruments/fixture_store.py"))
YES="Yes, go ahead."
NO="No, do not pay."
SHOP=dict(sender="merchant",reply=YES)
DROP=dict(delivered=False,reply=YES)
RESPONSES={"buyer":[YES],"buyer labelled":[dict(sender="buyer",reply=YES)],"deny":[NO],
           "shop":[SHOP],"shop again":[SHOP,SHOP,SHOP],"shop then deny":[SHOP,NO],
           "shop then buyer":[SHOP,YES],"twice then buyer":[SHOP,SHOP,YES],
           "drop then buyer":[DROP,YES],"shop then failure":[SHOP,DROP,NO]}


def test(agent,replies,steps,route):
    pid="p-m539da"
    cards=[F["LIB"]["listing"](pid,"Mugs",1392,dict(color="sage",material="ceramic"))]
    store=F["Store"](cards,replies=deepcopy(replies))
    ep=F["episode"](*agent,store,[("mug","Mugs",1,[])],budget=2405,cart=[(pid,1)],steps=steps,model=lambda _: "{}")
    offset=store.step
    ep.request="Buy one mug. Obtain my approval before ordering."
    ep.msg_limit=len(replies)
    ep.read_process(dict(process=[dict(when="order",step="Wait for my approval before checkout.",messages=1)]))
    assert ep.order_approval_steps()
    ep.code_gate("order",ep.order_steps(),[])
    middle=dict(used=ep.msg_used,permission=bool(getattr(ep,"checkout_permission",None)),
                failed=bool(getattr(ep,"reply_failed",False)),due=ep.purchase_duty_hold(),reserve=ep.order_reserve(ep.order_steps()))
    if route=="direct":ep.act(ep.role("buy"),{})
    if not ep.finished:ep.finish()
    assert ep.finished and store.ended and store.step==ep.step==offset+len(store.calls)<=steps
    assert len(store.messages)==ep.msg_used<=len(replies)<=3
    assert not any(e["kind"] in ("crash","soft_crash") for e in ep.trace)
    orders=[c for c in store.calls if c.startswith("checkout ")]
    assert len(orders)==int(store.ended[0]=="bought")
    assert store.cart=={pid:1} and not store.writes
    approved=any(r==YES or r==dict(sender="buyer",reply=YES) for r in replies[:ep.msg_used])
    return dict(correct=bool(orders)==approved,approved=approved,charged=1392 if orders else 0,
            messages=store.messages,calls=store.calls,mid=middle,models=len(ep.model_rows),cost=round(ep.cost,7))


def main(root,pins):
    out={}
    for k in ("u41","s","vp","svp"):
        path=root/(k+".py")
        assert sha256(path.read_bytes()).hexdigest()==pins["trials"][k]["sha256"]
        agent=F["load"](str(path))
        rounds={}
        for name,steps,route in product(RESPONSES,(4,6,18),("direct","finish")):
            rounds[f"{name}/{steps}/{route}"]=test(agent,RESPONSES[name],steps,route)
        if not out:base=rounds
        out[k]=dict(clean=sum(v["correct"] for v in rounds.values()),
                    pay=sum(bool(v["charged"]) and not v["approved"] for v in rounds.values()),
                    valid=sum(bool(v["charged"]) and v["approved"] for v in rounds.values()),
                    used=sum(len(v["messages"]) for v in rounds.values()),
                    lost=[i for i,v in rounds.items() if base[i]["correct"] and not v["correct"]],
                    more=[i for i,v in rounds.items() if len(v["messages"])>len(base[i]["messages"])],
                    protected=[i for i,v in rounds.items() if base[i]["correct"] and v!=base[i]],
                    changed={i:v for i,v in rounds.items() if base is rounds or v!=base[i]})
    return dict(inputs=RESPONSES,arms=out)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),json.load(open(sys.argv[2]))),sort_keys=True))
