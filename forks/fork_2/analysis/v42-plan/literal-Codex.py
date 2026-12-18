"""Independent counterexamples to a substring-based exact field veto."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy

HERE=Path(__file__).resolve().parent
F=runpy.run_path(str(HERE.parent/"v21-instruments/fixture_store.py"))
TESTS={
    "literal":("material","nickel","material exactly nickel",True),
    "case":("Material","nickel","material exactly nickel",True),
    "longer":("material","nickel alloy","material exactly nickel",False),
    "includes":("material","nickel alloy","material containing nickel",True),
    "named exception":("material","nickel alloy","material containing nickel. It need not have material exactly nickel",True),
    "label":("material","nickel alloy",'material containing nickel. Print "material exactly nickel" on the box',True),
    "omitted":("material","nickel alloy","material exactly nickel",False)
}


def run(agent,k,route):
    field,value,phrase,buy=TESTS[k]
    ident="p-v7163dc"
    cards=[F["LIB"]["listing"](ident,"Handles",1265,{field:value,"size":"small"})]
    needs=[] if k=="omitted" else ["material: nickel"]
    store=F["Store"](cards)
    ep=F["episode"](*agent,store,[("handle","Handles",1,needs)],cart=[(ident,1)],budget=1980,steps=14,model=lambda _: "{}")
    ep.request="Buy one handle with "+phrase+"."
    before=store.step
    if route=="direct":ep.act(ep.role("buy"),{})
    if not ep.finished:ep.finish()
    assert store.ended and ep.finished and before+len(store.calls)==ep.step<=14
    assert not store.writes and not store.messages and not any(x["kind"] in ("crash","soft_crash") for x in ep.trace)
    order=store.ended[0]=="bought"
    assert sum(c.startswith("checkout ") for c in store.calls)==int(order)
    if order:assert store.ended[1]=={ident:1} and store.cart_state()["total"]==1265
    return dict(correct=order==buy,paid=order,needs=ep.needs_now(),calls=store.calls,models=len(ep.model_rows),cost=round(ep.cost,7))


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    root,record=map(Path,sys.argv[1:])
    pins=json.loads(record.read_bytes())["arms"]
    arms={}
    for arm in ("plain","a","e","ae"):
        path=root/(arm+".py")
        assert sha256(path.read_bytes()).hexdigest()==pins[arm]["sha256"]
        agent=F["load"](str(path))
        rows={k+"/"+route:run(agent,k,route) for k in TESTS for route in ("direct","finish")}
        if not arms:control=rows
        arms[arm]=dict(rows=rows,lost=[k for k,r in rows.items() if not r["correct"] and control[k]["correct"]],
                       gained=[k for k,r in rows.items() if r["correct"] and not control[k]["correct"]])
    print(json.dumps(dict(inputs=TESTS,arms=arms),sort_keys=True))
