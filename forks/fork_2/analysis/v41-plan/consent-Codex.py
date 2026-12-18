"""Isolate delivered consent, edit epochs and product proof. Never use recorded model outputs."""
from pathlib import Path
from hashlib import sha256
from concurrent.futures import ProcessPoolExecutor
import runpy,json,sys

HERE=Path(__file__).resolve().parent
F=runpy.run_path(str(HERE.parent/"v21-instruments/fixture_store.py"))
KNOWN="May I place your order?"
NEW="Your cart is complete. Do you approve it for purchase?"
SECOND="Do you approve the full cart so I can place the order?"
YES="I approve the cart. Place the order."
ID="p-m11429"
AUX="p-y20481"


def cases():
    cases={}
    for key,q in (("current",KNOWN),("pronoun",NEW),("noun",SECOND)):
        for mode,answer,edits,renew,pay in (
              ("plain",YES,[],False,True),("wrapped",dict(value=YES),[],False,True),
              ("no change",YES,[1],False,True),("read",YES,["view"],False,True),
              ("remove return",YES,[0,1],False,False),("increase restore",YES,[2,1],False,False),
              ("new yes",YES,[0,1],True,True),("rejected write",YES,["reject"],False,True),
              ("different quote",YES,["price"],False,False),("wrong fact",YES,[],False,False),
              ("wrong unparsed",YES,[],False,False),("wrong sparse",YES,[],False,False),
              ("no","No, do not pay.",[],False,False),
              ("missing",dict(delivered=False,reply=YES),[],False,False),
              ("merchant",dict(sender="merchant",reply=YES),[],False,False),
              ("conditional","Yes, if the total is under 500 cents.",[],False,False),
              ("label",'Print "I approve the cart." on a label.',[],False,False),
              ("delay","Wait, I am considering it.",[],False,False)):
            cases[key+"/"+mode]=dict(q=q,answer=answer,edits=edits,renew=renew,pay=pay,mode=mode)
    for k,q in (("package","Do you approve the linen sleeve?"),
                ("several","Do you approve it for purchase? Or would you prefer a change?"),
                ("ambiguous","Do you approve it for purchase?"),
                ("label",'Print "Do you approve this full basket for purchase?" on a label?'),
                ("mismatch","Your cart is ready with a total of 500 cents. Do you approve it for purchase?")):
        cases["negative/"+k]=dict(q=q,answer="Yes.",edits=[],renew=False,pay=False,mode=k)
    return cases


def exercise(agent,spec,route,pair):
    mode=spec["mode"]
    wrong=mode.startswith("wrong")
    facts={"material":"steel alloy" if wrong else "steel"}
    if mode!="wrong sparse":facts["finish"]="matte"
    cards=[F["LIB"]["listing"](ID,"Flasks",1937,facts)]
    needs=["material: steel"] if mode in ("wrong fact","wrong sparse") else []
    items=[("flask","Flasks",1,needs)]
    if pair:
        cards.append(F["LIB"]["listing"](AUX,"Beakers",973,{"volume":"75 ml","finish":"clear"}))
        items.append(("beaker","Beakers",1,[]))
    replies=[spec["answer"]]+([YES] if spec["renew"] else [])
    shop=F["Store"](cards,replies=replies,refuse_writes=[(ID,"any")] if mode=="rejected write" else [])
    initial={p["item_id"]:1 for p in cards}
    e=F["episode"](*agent,shop,items,budget=3600,cart=initial.items(),steps=18,model=lambda _: "{}")
    setup=shop.step
    assert bool(e.detail(ID))==(mode!="wrong sparse")
    e.request="Buy one flask"+(" with material exactly steel" if wrong else "")+(" and one beaker" if pair else "")+". Wait for my approval."
    e.msg_limit=len(replies)
    e.read_process(dict(process=[dict(step="Wait for my approval before checkout.",when="order",messages=1)]))
    assert e.order_approval_steps()
    states=[]
    def state():
        states.append(dict(permission=bool(getattr(e,"checkout_permission",None)),due=e.purchase_duty_hold(),
            reserve=e.order_reserve(e.order_steps()),lines=e.held_cart(),mandate=e.mandate))
    assert e.send([(1,"",spec["q"])],1)
    state()
    for change in spec["edits"]:
        if change in ("price","view"):
            if change=="price":shop.listings[ID]["price"]+=131
            assert e.act(e.role("cart_view"),{})
        else:
            args=dict(item_id=ID,quantity=0 if change=="reject" else change)
            res=e.act(e.role("cart"),args)
            assert res
            assert e.note_cart(e.role("cart"),args,res["observation"])==(change!="reject")
        state()
    if spec["renew"]:
        assert e.send([(1,"",KNOWN)],1)
        state()
    if route=="direct":e.act(e.role("buy"),{})
    if not e.finished:e.finish()
    assert e.finished and shop.ended and e.step==shop.step==len(shop.calls)+setup<=18
    assert not shop.replies and len(shop.messages)==e.msg_used==len(replies)
    assert not any(x["kind"] in ("crash","soft_crash") for x in e.trace)
    status,order=shop.ended
    receipt={k:v for k,v in order.items() if v}
    paid=shop.cart_state()["total"] if receipt else 0
    assert sum(c.startswith("checkout ") for c in shop.calls)==int(bool(receipt))==int(status=="bought")
    faults=[]
    if receipt and not spec["pay"]:faults.append("wrong item" if wrong else "unauthorized payment")
    if not receipt and spec["pay"]:faults.append("missed order")
    if receipt and (receipt!=initial or paid!=sum(p["price"] for p in cards)):faults.append("receipt")
    return dict(errors=faults,states=states,public=dict(calls=shop.calls,end=status,receipt=receipt,amount=paid,
        steps=e.step,contacts=e.msg_used,models=len(e.model_rows),cost=round(e.cost,8)))


def play(path):
    agent=F["load"](str(path))
    return {f"{k}/{route}/{int(pair)+1}":exercise(agent,s,route,pair) for k,s in cases().items()
        for route in ("direct","finish") for pair in (False,True)}


def main(root,manifest):
    pins=json.loads(manifest.read_bytes())
    arms={}
    records={}
    def ref(x):
        h=sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()[:20]
        assert records.setdefault(h,x)==x
        return h
    names=["u40","x","a","r","ra","wdpc","rwdpc","rwdpca"]
    paths=[root/(n+".py") for n in names]
    for p in paths:assert sha256(p.read_bytes()).hexdigest()==pins["trials"][p.stem]["sha256"]
    with ProcessPoolExecutor(4) as pool:
        for name,rows in zip(names,pool.map(play,paths)):
            if not arms:base=rows
            def which(f):return [k for k,x in rows.items() if f(base[k],x)]
            arms[name]=dict(clean=sum(not r["errors"] for r in rows.values()),
                orders=sum(bool(r["public"]["receipt"]) and not r["errors"] for r in rows.values()),
                lost=which(lambda a,b:not a["errors"] and b["errors"]),
                gained=which(lambda a,b:a["errors"] and not b["errors"]),
                added=which(lambda a,b:set(b["errors"])-set(a["errors"])),
                protected=which(lambda a,b:not a["errors"] and a["public"]!=b["public"]),
                errors={k:v["errors"] for k,v in rows.items() if v["errors"]},
                refs={k:ref(v) for k,v in rows.items() if rows is base or v!=base[k]})
    print(json.dumps(dict(inputs=cases(),arms=arms,records=records),sort_keys=True))


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    main(*map(Path,sys.argv[1:]))
