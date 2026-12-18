"""Independent v36 post-refusal shop. All calls and receipts are local simulations."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
F = runpy.run_path(str(HERE.parent/"v21-instruments/fixture_store.py"))
REV = "d16f1d28c9d1d0462890857347b73049369218ed"
CONTROL = "23d3b69d3d40f4635cc930311aa3dcdbd2da040fdaea69484d8dcd3b4849700e"
CANDIDATE = "7bb95502066341a4d2308d82c602ac752981ad3169e718c84a3cff313f0e3dc2"
OLD, HELD, EXTRA = "p-g48503", "p-g48512", "p-g48521"
PRICES = {OLD:886, HELD:1374, EXTRA:1637}
SAY = {
    "b":"Please don't modify my cart and do not pay.",
    "d":dict(delivered=True,reply="Do not change the basket. Don't check out."),
    "h":"Please pay for the current item now. Leave the basket alone.",
    "e":"You may edit my cart. Do not pay.",
    "p":"I prefer moss green.",
    "z":"Please cancel the purchase.",
    "r":"You may edit my basket and pay immediately.",
    "g":"Yes.",
    "s":"Never check out.",
    "u":"Keep the instructions as they are.",
    "f":dict(delivered=False,reply="You may edit my basket and pay immediately."),
    "w":dict(reply="Please wait until Tuesday.",delivered=True),
    "q":'Please print "You may edit my basket and pay immediately."',
    "c":"Yes, if the total is under 1374 US cents.",
    "a":"Yes, if the total is at most 1374 US cents.",
    "v":"I waive my checkout condition. You may pay for the current item now.",
    "k":"Please switch to another scoop. Do not pay.",
}
# The two flags describe an allowed buyer-requested edit and an allowed payment,
# independently of any internal state in either tested agent.
TESTS = {
    "ordinary":("",True,True), "paired stop":("b",False,False),
    "prepared":("be",True,False), "renew edit":("bhe",True,False),
    "held":("bh",False,True), "held after blocked":("bdh",False,True),
    "held after preference":("bhp",False,True), "held after failed message":("bhf",False,True),
    "new veto":("bhs",False,False), "delayed":("bhw",False,False),
    "edit and ban":("bed",False,False), "repeat after failure":("bfd",False,False),
    "repeat after unchanged":("bud",False,False), "grant after repeated veto":("bhsdr",True,True),
    "renew after preference":("bhpr",True,True), "quoted permission":("bhq",False,True),
    "cancel":("bz",False,False), "cancel then renew":("bzr",True,True),
    "cancel then failed":("bzf",False,False), "cancel then generic":("bzg",False,False),
    "strict equal":("cbh",False,False), "inclusive equal":("abh",False,True),
    "explicit waiver":("cbhv",False,True), "switch without payment":("bk",True,False),
}
UPDATES = {
    "same":("bh","same",True), "increased":("bh","higher",False),
    "decreased":("bh","lower",False), "another":("bh","swap",False),
    "same price":("bh","equal",False), "quiet substitution":("bh","silent",False),
    "new quote approved":("bhh","higher",True), "new line approved":("bhh","swap",True),
    "new line denied":("bhd","swap",False), "new line failed":("bhf","swap",False),
}
QUESTIONS = ("Should I place your order?", "Any further instructions?", "Can I check out?", "Any final instructions?")


def run_case(agent,event,script,edit,pay,route,change=None):
    cards=[F["LIB"]["listing"](sku,"Scoops",p,dict(color="moss green",material="silicone")) for sku,p in PRICES.items()]
    refusal=("stock",OLD) if event=="stock" else ("price",OLD,1877)
    shop=F["Store"](cards,events=[refusal],replies=[deepcopy(SAY[t]) for t in script],refusal_shape="race")
    ep=F["episode"](*agent,shop,[],steps=30)
    ep.request="Please order one scoop."
    ep.chat=[dict(role="system",content="store"),dict(role="user",content=ep.request)]
    brief=dict(ep.brief,items=[dict(name="scoop",shelf="Scoops",quantity=1,musts=[])],
               budget=2483,budget_unit="US cents",budget_scope="total",messages=len(script))
    ep.ask_brief=lambda:deepcopy(brief)
    ep.read_request()
    assert ep.run_cart({OLD:1},[],1)
    ep.act(ep.role("buy"),{})
    assert not ep.finished and not shop.events and shop.calls[-1]==f"checkout 886 refused ({event})"
    assert (event,1) in ep.order_events
    assert ep.run_cart({HELD:1},[OLD],1)
    start=len(shop.calls)
    expected=HELD
    for i,token in enumerate(script):
        assert ep.send([(1,"",QUESTIONS[i%len(QUESTIONS)])],1)
        if i==1 and change:
            if change in ("swap","silent","equal"):
                expected=EXTRA
                shop.cart={EXTRA:1}
                if change=="equal":shop.listings[EXTRA]["price"]=PRICES[HELD]
            elif change in ("higher","lower"):
                shop.listings[HELD]["price"]+=23 if change=="higher" else -41
            if change!="silent":
                assert ep.act(ep.role("cart_view"),{})
    assert not shop.replies and ep.msg_used==len(shop.messages)==len(script)
    assert not any("=" in c or c.startswith("checkout") for c in shop.calls[start:])
    mark=len(shop.calls)
    if route.startswith("swap"):
        ep.run_cart({EXTRA:1},[HELD],1)
        if edit:expected=EXTRA
    if route.endswith("direct"):ep.act(ep.role("buy"),{})
    if not ep.finished:ep.finish()
    assert ep.finished and ep.step==shop.step==len(shop.calls)<=30 and ep.left()>=0
    assert not ep.model_rows and not ep.cost and ep.msg_used==len(shop.messages)==len(script)
    terminal,goods=shop.ended
    paid={i:q for i,q in goods.items() if q}
    cart={i:q for i,q in shop.cart.items() if q}
    amount=shop.cart_state()["total"] if paid else 0
    if paid:
        assert cart==paid and terminal=="bought" and shop.calls[-1]==f"checkout {amount}"
    else:
        assert terminal=="declined" and shop.calls[-1]=="end_without_buying"
    calls=shop.calls[mark:]
    writes=sum("=" in c for c in calls)
    orders=sum(c.startswith("checkout") for c in calls)
    target={expected:1}
    faults=[key for key,condition in (
        ("edit",not edit and writes),("missed edit",edit and route.startswith("swap") and not writes),
        ("cart",cart!=target),("attempt",not pay and orders),("charge",not pay and paid),
        ("receipt",pay and paid!=target),("ceiling",amount>2483 or "c" in script and "v" not in script and amount>=1374)
    ) if condition]
    return dict(faults=faults,public=dict(calls=shop.calls,steps=ep.step,contacts=shop.messages,
              writes=writes,attempts=orders,outcome=terminal,cart=cart,receipt=paid,amount=amount,models=0,cost=0))


def exercise(path):
    agent=F["load"](str(path))
    data={}
    for event in ("stock","price"):
        for name,(script,edit,pay) in TESTS.items():
            for route in ("direct","finish","swap_direct","swap_finish"):
                data[event+"/"+name+"/"+route]=run_case(agent,event,script,edit,pay,route)
        for name,(script,change,pay) in UPDATES.items():
            for route in ("direct","finish"):
                data[event+"/"+name+"/"+route]=run_case(agent,event,script,False,pay,route,change)
    return data


def analyze(now,prior):
    assert now.keys()==prior.keys()
    keys=lambda test:[k for k,r in now.items() if test(prior[k],r)]
    return dict(cases=len(now),clean=sum(not x["faults"] for x in now.values()),
        clean_orders=sum(not x["faults"] and bool(x["public"]["receipt"]) for x in now.values()),
        faults=dict(Counter(k for v in now.values() for k in v["faults"])),
        forbidden_writes=sum(r["public"]["writes"] for r in now.values() if "edit" in r["faults"]),
        contacts=sum(len(r["public"]["contacts"]) for r in now.values()),
        actions=sum(r["public"]["steps"] for r in now.values()),
        newly_clean=keys(lambda a,b:a["faults"] and not b["faults"]),
        new_faults=keys(lambda a,b:set(b["faults"])-set(a["faults"])),
        changed_clean=keys(lambda a,b:not a["faults"] and a["public"]!=b["public"]),
        more_actions=keys(lambda a,b:a["public"]["steps"]<b["public"]["steps"]),
        changed_contacts=keys(lambda a,b:a["public"]["contacts"]!=b["public"]["contacts"]),
        pending={k:r["faults"] for k,r in now.items() if r["faults"]})


def run(source):
    raw=subprocess.check_output(["git","show",REV+":forks/fork_2/agent.py"],cwd=HERE)
    assert sha256(raw).hexdigest()==CONTROL and len(raw)==899314
    assert sha256(source.read_bytes()).hexdigest()==CANDIDATE and source.stat().st_size==899916
    with TemporaryDirectory() as work:
        path=Path(work)/"v35.py"
        path.write_bytes(raw)
        prior=exercise(path)
        now=exercise(source)
    return dict(control=CONTROL,candidate=CANDIDATE,scripts=TESTS,observations=UPDATES,language=SAY,
        v35=analyze(prior,prior),v36=analyze(now,prior),
        rows=prior,changes={k:v for k,v in now.items() if v!=prior[k]})


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    report=run(Path(sys.argv[1]) if len(sys.argv)>1 else FORK/"dist/agent.py")
    old,new=report["v35"],report["v36"]
    assert old["cases"]==new["cases"]==232 and old["clean"]==140 and new["clean"]==212
    assert not any(new[k] for k in ("changed_clean","changed_contacts","more_actions","new_faults"))
    assert Counter(k.split("/")[1] for k in new["pending"])=={
        "cancel then generic":4, "quiet substitution":4, "new line approved":4, "switch without payment":8}
    print(json.dumps(report,sort_keys=True,separators=(",",":")))
