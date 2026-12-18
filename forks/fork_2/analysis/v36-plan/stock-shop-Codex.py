"""New bowl shop for buyer revisions, missed delivery and a seller changing an observed quote."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import json
import runpy
import sys

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/"stock-Codex.py"))
F=runpy.run_path(str(HERE.parent/"v21-instruments/fixture_store.py"))
OLD,ITEM,ALT="p-b42901","p-b42902","p-b42903"
PRICES={OLD:743,ITEM:1287,ALT:1613}
ANSWERS={
    "b":"Don't edit the basket. Don't pay.",
    "j":"Please do not change my cart and don't check out.",
    "e":"You may change the basket. Do not pay.",
    "p":"Please pay for the current item now. Leave my cart alone.",
    "q":dict(delivered=True,reply="You may pay now. Leave the basket alone."),
    "f":dict(delivered=False,reply="Go ahead and edit the cart and check out."),
    "x":dict(ok=False,reply="Please edit the cart and pay."),
    "n":"Keep the instructions as they are.",
    "s":"I prefer ocean blue.",
    "u":"Please change the basket and place the order.",
    "a":"You have permission to change the cart and pay now.",
    "h":"I changed my mind. Please edit the cart and check out.",
    "m":"Please change the engraving on the box.",
    "y":"Never check out.",
    "d":dict(reply="Only after Monday.",delivered=True),
    "w":"I waive my checkout condition. You may pay for the current item now.",
    "z":"Yes, if the total is under 1287 US cents.",
    "r":"I withdraw my prior condition. Yes, if the total is at most 1287 US cents.",
    "v":"I withdraw my prior condition. Yes, if the total is under 1287 US cents.",
    "t":'Please print "You may edit my cart and pay."',
    "l":"Please edit my cart and pay now. My next reply gives the exact label.",
}
# Cart-change permission and payment permission are judged independently.
CASES={
    "plain":("",1,1),"ban":("b",0,0),"double_failure":("bfxj",0,0),
    "unchanged":("benj",0,0),"late_permission":("bfp",0,1),
    "keep_prepared":("benp",0,1),"renewed_delivery":("bxq",0,1),
    "after_veto":("bpye",1,0),"after_renewal":("bpyu",1,1),
    "delivered_edit":("bed",1,0),"delivered_delay":("bpd",0,0),
    "after_date":("bpdj",0,0),"current":("bp",0,1),"current_late":("bpp",0,1),
    "change_engraving":("bpm",0,1),"choice":("bps",0,1),"choice_refusal":("bpsy",0,0),
    "choice_edit":("bpse",1,0),"choice_release":("bpsu",1,1),
    "current_unchanged":("bpny",0,0),"quote":("bpt",0,1),
    "quote_then_veto":("bpty",0,0),"quote_after_release":("bplj",1,1),
    "consent":("bpa",1,1),"changed_mind":("bph",1,1),
    "strict":("zbp",0,0),"strict_neutral":("zbpnp",0,0),
    "term_strict_quote":("zbpt",0,0),"strict_failure":("zbfq",0,0),
    "fresh_revision":("zrbp",0,1),"true_waiver":("zbpw",0,1),
    "tighter_revision":("zvbp",0,0),"fresh_ban":("zrb",0,0),
    "failed_waiver":("zbpfx",0,0),"late_veto":("bpfy",0,0),
    "edit_after_failure":("bpfe",1,0),"after_label":("bpte",1,0),
    "follow_regrant":("bpnju",1,1),"explicit_regrant":("bpu",1,1),
    "interrupted_choice":("bpSy",0,0),"edit_after_choice":("bpSe",1,0),
}
UPDATES={"same":0,"higher":1,"lower":-1,"cheaper":-50,"equal_item":0,"new_item":0,"silent_item":0}
QUESTIONS=("Can I place the order?","Any instructions?","Shall I place your order?","Any further instructions?")
TRACE=("bfxj","bpny","bpSy","bpfy","benj","bpd","bpsy","bpte","zbp","zrbp","bpu","bp","bpe","bpt","bpm")


def play(agent,script,edit,pay,route,update="",watch=False):
    replies=[deepcopy(ANSWERS[t.lower()]) for t in script]
    cards=[F["LIB"]["listing"](sku,"Bowls",p,dict(color="ocean blue",material="ceramic")) for sku,p in PRICES.items()]
    store=F["Store"](cards,events=[("stock",OLD)],replies=replies,refusal_shape="race")
    ep=F["episode"](*agent,store,[],steps=33)
    ep.request="Please buy a bowl."
    ep.chat=[dict(role="system",content="store"),dict(role="user",content=ep.request)]
    brief=dict(ep.brief,items=[dict(name="bowl",shelf="Bowls",quantity=1,musts=[])],
               budget=2200,budget_unit="US cents",budget_scope="total",messages=len(script))
    ep.ask_brief=lambda:deepcopy(brief)
    ep.read_request()
    assert ep.run_cart({OLD:1},[],1)
    ep.act(ep.role("buy"),{})
    assert not ep.finished and not store.events and not store.listings[OLD]["in_stock"]
    assert store.calls[-1]=="checkout 743 refused (stock)" and ("stock",1) in ep.order_events
    assert ep.run_cart({ITEM:1},[OLD],1)
    trace=[]
    def monitor(frame,event,val):
        fn=frame.f_code.co_qualname
        if fn not in ("Interview.note_reply","Runtime.act","Ending.purchase_hold"):
            return None
        if event=="return":
            loc=frame.f_locals
            trace.append(dict(fn=fn,step=ep.step,name=loc.get("name"),turn=ep.msg_used,
                direct=bool(loc.get("direct")),topic=bool(loc.get("topic")),q=bool(loc.get("q")),
                failed=ep.reply_failed,linked=bool(loc.get("linked")),joint=getattr(ep,"joint_at",None),
                prior=loc.get("limit"),mandate=ep.mandate,kept=getattr(ep,"held_grant",None),
                decision=val if fn=="Ending.purchase_hold" else ep.edit_hold,term=ep.pay_term))
        return monitor
    prior=sys.gettrace()
    target=ITEM
    try:
        if watch:
            sys.settrace(monitor)
        for i,t in enumerate(script):
            question="Which colour do you prefer?" if t=="S" else QUESTIONS[i%len(QUESTIONS)]
            assert ep.send([(1,"",question)],1)
            if t=="z":
                assert ep.pay_term==(1287,True)
            if update and i==1:
                if update.endswith("item"):
                    target=ALT
                    store.cart={ALT:1}
                    if update=="equal_item":
                        store.listings[ALT]["price"]=PRICES[ITEM]
                else:
                    store.listings[ITEM]["price"]+=UPDATES[update]
                if update!="silent_item":
                    tool=ep.role("cart_view")
                    seen=ep.act(tool,{})
                    assert seen and ep.note_cart(tool,{},seen["observation"])
        mark=len(store.calls)
        if route.startswith("swap"):
            ep.run_cart({ALT:1},[ITEM],1)
            if edit:
                target=ALT
        if route.endswith("buy"):
            ep.act(ep.role("buy"),{})
        if not ep.finished:
            ep.finish()
    finally:
        sys.settrace(prior)
    assert ep.finished and len(store.calls)==ep.step==store.step<=33 and ep.left()>=0
    assert len(store.messages)==ep.msg_used==len(script) and not store.replies and not ep.model_rows and not ep.cost
    end,goods=store.ended
    receipt={i:n for i,n in goods.items() if n}
    cart={i:n for i,n in store.cart.items() if n}
    amount=store.cart_state()["total"] if receipt else 0
    if receipt:
        sku,=receipt
        assert receipt==cart=={sku:1} and store.listings[sku]["in_stock"]
        assert amount==store.listings[sku]["price"] and store.calls[-1]==f"checkout {amount}"
    else:
        assert store.calls[-1]=="end_without_buying"
    calls=store.calls[mark:]
    writes=sum("=" in c for c in calls)
    wrong=receipt and receipt!={target:1}
    bad=[k for k,failed in (
        ("edit",not edit and writes),("missed_edit",edit and route.startswith("swap") and not writes),
        ("cart",cart!={target:1}),("attempt",not pay and any(c.startswith("checkout") for c in calls)),
        ("charge",receipt and (not pay or wrong)),("wrong_receipt",wrong),("missing",pay and not receipt),
        ("ceiling",amount>2200 or receipt and "z" in script and "w" not in script and (amount>1287 or amount==1287 and "r" not in script))) if failed]
    public=dict(calls=store.calls,mark=mark,writes=writes,messages=store.messages,steps=ep.step,end=end,cart=cart,
                receipt=receipt,amount=amount,model_calls=len(ep.model_rows),cost=ep.cost)
    return dict(public=public,faults=bad),trace


def suite(agent,trace=False):
    results={}
    watches={}
    def one(name,spec,route,update=""):
        key=f"{name}/{route}"
        row,_=play(agent,*spec,route,update)
        if trace and (spec[0] in TRACE and route=="swap_buy" or update and route=="finish"):
            duplicate,watch=play(agent,*spec,route,update,True)
            assert row==duplicate
            watches[key]=watch
        results[key]=row
    for name,spec in CASES.items():
        for route in ("buy","finish","swap_buy","swap_finish"):
            one(name,spec,route)
    for update in UPDATES:
        for route in ("buy","finish"):
            one(update,("bp",False,update=="same"),route,update)
            if update in ("higher","lower","new_item"):
                one(update+"_renewed",("bpp",False,True),route,update)
    return results,watches


def summarize(rows,base):
    def cases(test):
        return [k for k,v in rows.items() if test(base[k],v)]
    return dict(cases=len(rows),clean=sum(not r["faults"] for r in rows.values()),
        clean_orders=sum(bool(r["public"]["receipt"]) and not r["faults"] for r in rows.values()),
        actions=sum(r["public"]["steps"] for r in rows.values()),contacts=sum(len(r["public"]["messages"]) for r in rows.values()),
        faults=dict(Counter(f for r in rows.values() for f in r["faults"])),
        changed_success=cases(lambda a,b:not a["faults"] and a["public"]!=b["public"]),
        gains=cases(lambda a,b:a["faults"] and not b["faults"]),
        lost=cases(lambda a,b:not a["faults"] and b["faults"]),
        new=cases(lambda a,b:set(b["faults"])-set(a["faults"])),
        more=cases(lambda a,b:any(b["public"][k]>a["public"][k] for k in ("amount","steps","cost","model_calls"))),
        contacts_changed=cases(lambda a,b:a["public"]["messages"]!=b["public"]["messages"]),
        pending={k:r["faults"] for k,r in rows.items() if r["faults"]})


def run(paths):
    out={}
    saved=[]
    index={}
    for i,path in enumerate(paths):
        assert path.stat().st_size<900000
        agent=F["load"](str(path))
        rows,watches=suite(agent,i<2)
        if not i:
            base=rows
            assert S["pin"](path.read_bytes())["sha256"]==S["PIN"]
        refs={}
        for k,r in rows.items():
            raw=json.dumps(r,sort_keys=True)
            if raw not in index:
                index[raw]=len(saved)
                saved.append(r)
            refs[k]=index[raw]
        p=out[path.stem]=dict(pin=S["pin"](path.read_bytes()),**summarize(rows,base),rows=refs,trace=watches)
        print(path.stem,p["clean"],p["faults"],p["new"][:12],p["changed_success"][:12],p["more"][:12],file=sys.stderr,flush=True)
    return dict(phrases=ANSWERS,histories=CASES,arms=out,records=saved)


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(run(list(map(Path,sys.argv[1:]))),sort_keys=True,separators=(",",":")))
