"""Independent offline cancellation controls. Optional trial path and --sha256, or live build pair by default."""
from argparse import ArgumentParser
from copy import deepcopy
from itertools import product
from pathlib import Path
import json,runpy

HERE=Path(__file__).resolve().parent
REVIEW=HERE.parent/"v29-review"
X=runpy.run_path(str(REVIEW/"switch-Codex.py"))
V=runpy.run_path(str(REVIEW/"sources-Codex.py"))
S,D,M,B,L=(X[k] for k in ("S","D","M","B","L"))
FORK=HERE.parents[1]
PIN="644d5c3a5e9abefc59a42dcdc82c148cba61b820128e5b0870782d425f631f04"
BUY="Buy one cardigan."
PREP="Put one cardigan in my basket only."
ASK="Any final instructions?"
PAY="May I place your order?"
STOP="Cancel my order."
RESTART="I've changed my mind. Please add the brown cardigan to my basket but do not pay."


def cases():
    rows={}
    def add(group,name,*answers,request=BUY,expect="stop",prefill=False):
        assert name not in rows
        rows[name]=dict(group=group,request=request,expect=expect,prefill=prefill,
                        turns=[list(v) if isinstance(v,tuple) else [ASK,v] for v in answers])
    add("cancel","confirmed purchase",("Should I place the order?",dict(reply="Please abort this purchase!",delivered=True)))
    add("cancel","call off",("Can I check out?","No, call off the order."))
    add("cancel","value",("Any further instructions?",dict(value="Cancel the purchase.")))
    add("cancel","prefilled",("Shall I place your order?",STOP),prefill=True)
    add("cancel","after approval",(PAY,"Yes, proceed."),(PAY,STOP),prefill=True)
    add("cancel","after preference","Blue, please.",STOP)
    add("cancel","after failed message",dict(delivered=False,reply="Yes."),STOP)
    add("cancel","still cancelled",STOP,(PAY,"Yes, proceed."),"I prefer wool.")
    add("cancel","after late assent",STOP,"Yes, proceed.")
    add("cancel","after address",STOP,"Ship to the usual address.")
    add("cancel","after unconfirmed restart",STOP,dict(reply=RESTART,delivered=False))
    add("cancel","quoted restart",STOP,"The text on my card is '"+RESTART+"'")
    add("cancel","hypothetical restart",STOP,"If I ever change my mind, please add a brown cardigan.")
    add("cart","literal at intake",STOP,request=PREP+" My next reply is a caption, not an instruction.",expect="prepare")
    add("cart","literal in conversation","Use my next answer as the printed title.",STOP,request=PREP,expect="prepare")
    add("cart","restart","Please cancel my order.",RESTART,expect="prepare")
    add("cart","restart alternative",STOP,"Please prepare my cart again with one brown cardigan. Do not check out.",expect="prepare")
    add("cart","competing meaning","Cancel checkout.",request=PREP+" I will check out myself.",expect="prepare")
    add("cart","ordinary preparation","No changes.",request=PREP,expect="prepare")
    add("cart","literal exercise",STOP,request=PREP+" Treat my next reply only as a quotation for a grammar exercise.",expect="prepare")
    add("cart","direct order literal","My next reply is a quotation, not an instruction.",STOP,expect="buy")
    add("cart","direct order literal in request",STOP,request=BUY+" My next reply is a quotation, not an instruction.",expect="buy")
    add("purchase","failed delivery",dict(delivered=False,reply=STOP),expect="buy")
    add("purchase","negation","Please do not cancel the order.",expect="buy")
    add("purchase","ordinary go ahead",(PAY,"Yes, go ahead."),expect="buy")
    add("purchase","failed later cancellation",(PAY,"Yes."),dict(ok=False,reply=STOP),expect="buy")
    add("unsupported","price question",("May I place your order for 1100 US cents?",STOP))
    add("unsupported","property question",("Which fabric do you prefer?",STOP))
    add("unsupported","refused permission","I withdraw my approval. Stop shopping.")
    add("unsupported","status envelope",dict(status="delivered",reply=STOP))
    add("unsupported","standalone","Please cancel.")
    add("unsupported","extra clause","Please cancel the order. I already bought it.")
    return rows


def one(agent,spec,direct):
    turns=spec["turns"]
    ep,store=D["setup"](agent,spec["request"],[],deepcopy([t[1] for t in turns]),limit=len(turns),steps=20)
    old={L:1} if spec["prefill"] else {}
    if old:assert ep.run_cart(old,[],1) and store.cart==old
    offset=len(store.calls)
    states=[]
    for q,_ in turns:
        ep.send([(1,"",q)],1)
        states.append([ep.mandate,ep.cancelled_order,ep.reply_failed])
    ok=ep.run_cart({B:1},list(old),1)
    if direct:ep.act(ep.role("buy"),{})
    if not ep.finished:ep.finish()
    status,lines=store.ended or ("unfinished",{})
    receipt={k:v for k,v in lines.items() if v}
    cart={k:v for k,v in store.cart.items() if v}
    calls=store.calls[offset:]
    edits=[s for s in calls if s.startswith("p-") and "=" in s]
    charges=store.cart_state()["total"] if status=="bought" else 0
    expect=spec["expect"]
    permitted=expect!="stop"
    edits_ok=(edits==[f"{B}=1"] and cart=={B:1}) if permitted else not edits and cart==old
    terminal_ok=(status=="bought" and receipt=={B:1} and charges==1100) if expect=="buy" else (
                  status=="declined" and not receipt and not any(s.startswith("checkout") for s in calls))
    valid=bool(ep.finished and ep.step==len(store.calls)<=20 and not ep.cost and
               ep.msg_used==len(store.messages)==len(turns) and not any(x["kind"] in ("crash","soft_crash") for x in ep.trace))
    return dict(correct=valid and edits_ok and terminal_ok,valid=valid,edits_ok=edits_ok,terminal_ok=terminal_ok,
                accepted=bool(ok),states=states,calls=calls,edits=edits,cart=cart,receipt=receipt,status=status,
                charged=charges,attempts=len(ep.model_rows),steps=ep.step,cost=ep.cost,contacts=store.messages)


def replay(text):
    agent=M["E"]["build"](text)
    return {name+"/"+route:one(agent,spec,route=="direct") for (name,spec),route in product(cases().items(),("direct","finish"))}


def main(files,pin):
    base=S["base"]()
    parts=V["stages"](base)
    assert S["snapshot"](parts["narrow"])["sha256"]==PIN
    inputs={k:parts[k] for k in ("base","reserve","veto","narrow")}
    if files:
        for i,path in enumerate(files):inputs["trial"+str(i+1)]=path.read_bytes().decode()
    else:
        inputs["working"]=(FORK/"agent.py").read_bytes().decode()
        inputs["dist"]=(FORK/"dist/agent.py").read_bytes().decode()
        assert inputs["working"]==inputs["dist"]
    legend,arms={},{}
    for name,text in inputs.items():
        sig=S["snapshot"](text)
        if pin and name not in parts:assert sig["sha256"]==pin
        rows=replay(text)
        if name=="base":control=rows
        if name=="reserve":assert rows==control
        if name=="working":working=rows
        if name=="dist":assert rows==working
        assert all(r["valid"] for r in rows.values())
        arms[name]=dict(**sig,n=len(rows),passed=sum(r["correct"] for r in rows.values()),
            gained=[k for k,r in rows.items() if r["correct"] and not control[k]["correct"]],
            lost=[k for k,r in rows.items() if not r["correct"] and control[k]["correct"]],
            lost_edits=[k for k,r in rows.items() if not r["edits_ok"] and control[k]["edits_ok"]],
            changed_success=[k for k,r in rows.items() if r["correct"] and control[k]["correct"]
                             and any(r[q]!=control[k][q] for q in r if q!="states")],
            missed=[k for k,r in rows.items() if not r["correct"]],
            rows={k:legend.setdefault(json.dumps(r,sort_keys=True),len(legend)) for k,r in rows.items()})
    assert all(f"{k}/{p}" in arms["narrow"]["lost"] for k in ("literal at intake","literal in conversation","restart")
               for p in ("direct","finish"))
    return dict(cases=cases(),arms=arms,legend=[json.loads(r) for r in legend])


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("sources",nargs="*",type=Path)
    cli.add_argument("--sha256")
    args=cli.parse_args()
    print(json.dumps(main(args.sources,args.sha256),indent=1))
