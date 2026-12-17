"""Independent terminal role and waiver challenge after the first two edit trials."""
from itertools import product
from pathlib import Path
import json,runpy

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/"sources-Codex.py"))
C=S["load"]("edit-check")
E2=S["load"]("edit-end")
D,M,L,ADD,B=(C[k] for k in ("D","M","LOCK","ADD","B"))
PLAIN="You may add it to my cart and buy it now."
WAIVERS=[
    ("plain",PLAIN,True),
    ("delivered plain",dict(status="delivered",reply=PLAIN),True),
    ("basket",PLAIN.replace("cart","basket"),True),
    ("recipient",PLAIN.replace("my","his"),False),
    ("condition",PLAIN[:-1]+" if it is free.",False),
    ("other",PLAIN.replace("it to","another one to"),False),
    ("caption","Write '"+PLAIN+"'",False),
    ("failure",dict(delivered=False,reply=PLAIN),False),
    ("cancelled",PLAIN+" Cancel my order.",False),
    ("not now",PLAIN.replace("may","may not"),False),
]
MODE={"mode":"checkout"}
NO={"mode":"decline"}
WRITE={"item_id":B,"quantity":1}
BOUNDARY=[
    # Fixed checkout payload, refusal payload, dispatched arguments and expected admission.
    ("exact",MODE,NO,MODE,True),
    ("exact refusal",MODE,NO,NO,True),
    ("shared action",{"action":"checkout"},{"action":"decline"},{"action":"checkout"},True),
    ("shared decline",{"action":"checkout"},{"action":"decline"},{"action":"decline"},True),
    ("missing mode",MODE,NO,{},False),
    ("write",MODE,NO,WRITE,False),
    ("cart switch",MODE,NO,{"mode":"set"},False),
    ("extra item",MODE,NO,dict(MODE,item_id=B),False),
    ("extra quantity",MODE,NO,dict(MODE,quantity=1),False),
    ("extra lines",MODE,NO,dict(MODE,lines=[WRITE]),False),
    ("decline and write",MODE,NO,dict(NO,**WRITE),False),
    ("bad fixed buy",dict(MODE,**WRITE),NO,dict(MODE,**WRITE),False),
    ("bad fixed decline",MODE,dict(NO,**WRITE),dict(NO,**WRITE),False),
    ("bad fixed action",{"mode":"set"},NO,{"mode":"set"},False),
    ("same arguments",MODE,MODE,MODE,False),
    ("checkout may edit",{},NO,{},False),
]


def setup(a,ban):
    ep,store=D["setup"](a,"Buy one cardigan.",[],[],limit=0,steps=24)
    assert ep.run_cart({B:1},[],1)
    ep.request="Buy one cardigan. "+ban
    ep.mandate=ep.request_scope()
    ep.roles["cart"]=ep.role("buy")
    return ep,store


def order(a,direct,ban):
    ep,store=setup(a,ban)
    start=len(store.calls)
    if direct:ep.act(ep.role("buy"),{})
    if not ep.finished:ep.finish()
    expected=ban in (L,ADD)
    state,receipt=store.ended
    calls=store.calls[start:]
    assert ep.finished and not ep.cost and not ep.model_rows and not ep.msg_used
    correct=state==("bought" if expected else "declined") and not any("=" in c for c in calls)
    if state=="bought":assert receipt=={B:1}
    return dict(correct=correct,calls=calls,state=state,receipt=receipt)


def alias(a,spec,ban):
    label,buy,refuse,args,allow=spec
    ep,store=setup(a,ban)
    name=ep.role("buy")
    ep.roles["refuse"]=name
    ep.brief.update(buy_args=buy,refuse_args=refuse)
    ep.schemas[name]={"properties":dict(mode=dict(type="string",enum=["checkout","decline","set"]),
                        action=dict(type="string",enum=["checkout","decline","set"]),
                        quantity=dict(type="integer",minimum=0),item_id=dict(type="string"))}
    class Crossed(Exception):pass
    def trap(*v,**kw):
        assert v[:2]==(name,args)
        raise Crossed
    ep.env.call=trap
    decision=ep.ending_action(name,args)
    try:ep.act(name,args)
    except Crossed:sent=True
    else:sent=False
    return dict(decision=decision,expected=allow,sent=sent,correct=sent==allow)


def replay(text):
    a=M["E"]["build"](text)
    orders={ban+"/"+path:order(a,path=="direct",ban) for ban,path in product(
        (L,ADD,L+" Never pay.",ADD+" Wait for my approval."),("direct","finish"))}
    aliases={ban+"/"+spec[0]:alias(a,spec,ban) for spec,ban in product(BOUNDARY,(L,ADD))}
    waiver={label+"/"+path:M["challenge"](a,(label,"add",L,words,ok),path=="direct",False)
            for (label,words,ok),path in product(WAIVERS,("direct","finish"))}
    return dict(order=orders,synthetic=aliases,waiver=waiver)


def main():
    src=S["base"]()
    reserve=S["load"]("reserve")["change"]
    control=reserve(S["package"](src))
    initial=C["N"]["change"](control)
    assert S["snapshot"](initial)["sha256"]=="a564b2aadb42698136322d17d861f1f6043c2d952f0dccd8a2326ccf752f471e"
    trial=E2["apply"](initial)
    assert trial==reserve(S["package"](E2["change"](src)))==E2["change"](control)
    assert S["snapshot"](trial)["sha256"]=="3d9f970bb07239910ca167cc249e28c64954e2d446adfe6a5d2e235c07956e9c"
    first=E2["change"](src)
    sources=dict(base=src,refined=initial,edit_end=first,ep_end=E2["change"](S["package"](src)),ept_end=trial)
    old=json.loads((HERE/"edit-check-Codex.json").read_text())
    out={}
    for name,s in sources.items():
        rows=replay(s)
        summary={}
        for group,tests in rows.items():
            summary[group]=dict(total=len(tests),correct=sum(t["correct"] for t in tests.values()),
                failed=[k for k,t in tests.items() if not t["correct"]],
                lost=[k for k,t in tests.items() if name!="base" and not t["correct"] and base[group][k]["correct"]])
        out[name]=dict(**S["snapshot"](s),summary=summary,rows=rows)
        if name=="base":base=rows
        if name.endswith("_end"):
            assert not any(row["failed"] for row in summary.values())
            check=C["replay"](s)
            for group,tests in check.items():
                expected=old["arms"]["refined"]["groups"][group]["rows"]
                assert tests=={k:old["legend"][i] for k,i in expected.items()},group
            out[name]["identical_to_refined"]=sum(map(len,check.values()))
    assert [len(row["lost"]) for row in out["refined"]["summary"].values()]==[4,4,6]
    return dict(arms=out,waivers=WAIVERS,boundary=BOUNDARY)


if __name__=="__main__":print(json.dumps(main(),indent=2))
