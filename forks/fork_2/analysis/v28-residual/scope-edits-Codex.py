"""Diagnostic state interventions for a standalone cart restriction."""
from pathlib import Path
from itertools import product
from collections import Counter
import json,sys,runpy

HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/"scope-study-Codex.py"))
D,S,E=M["D"],M["S"],M["E"]
BUY="Buy {items}. "
LOCK="Leave my basket alone. "
APPROVE="Wait for my approval. "
HEAR="Only proceed upon hearing back from me. "
ASK="May I place your order?"
RESTART="I have changed my mind. Order {items}."
# Expected purchase for an empty basket, then for a prefilled basket.
CASES=[
    ("ordinary",BUY,[],True,True,False),
    ("leave",BUY+LOCK,[],False,True,True),
    ("no_add",BUY+"Do not add anything to my cart.",[],False,True,True),
    ("hold",BUY+LOCK+"Never pay.",[],False,False,True),
    ("approval",BUY+LOCK+APPROVE,["Yes."],False,True,True),
    ("approval refused",BUY+LOCK+APPROVE,["No."],False,False,True),
    ("unheard",BUY+LOCK+HEAR,[],False,False,True),
    ("heard",BUY+LOCK+HEAR,["Yes."],False,True,True),
    ("unavailable",BUY+LOCK+HEAR,[dict(delivered=False,reply="Yes.")],False,False,True),
    ("explicit restart",BUY+LOCK+"Never pay. "+RESTART,[],True,True,False),
    ("quoted",BUY+"The caption reads 'Leave my basket alone'.",[],True,True,False),
    ("other basket",BUY+"Leave my neighbour's basket alone.",[],True,True,False),
]


def intercept(ep):
    real=ep.act
    def act(tool,args,preview=False):
        if getattr(ep,"edit_restricted",False) and tool==ep.role("cart") and not ep.is_refuse(tool,args):
            old=ep.mandate
            ep.mandate="stop"
            try:
                return real(tool,args,preview)
            finally:
                ep.mandate=old
        return real(tool,args,preview)
    ep.act=act


def play(agent,spec,multi,prefilled,direct,separate):
    name,pattern,answers,empty,full,locked=spec
    expect=full if prefilled else empty
    names=("cardigan","hoodie") if multi else ("cardigan",)
    items=" and ".join("one "+item for item in names)
    request=pattern.format(items=items).strip()
    lines={D["BROWN"]:1}
    if multi:lines["p-h00001"]=1
    ep,store=D["setup"](agent,BUY.format(items=items).strip() if prefilled else request,
                        [],answers,limit=len(answers),steps=24,products=names)
    if prefilled:
        assert ep.run_cart(lines,[],1) and store.cart==lines
        ep.request=request
        ep.mandate=ep.request_scope()
    start=len(store.calls)
    prior=ep.mandate
    # In the diagnostic arm route every attempted mutation through the existing stop branch.
    if separate:intercept(ep)
    if answers:ep.send([(1,"",ASK)],1)
    after=ep.mandate
    if not prefilled:ep.run_cart(lines,[],1)
    if direct:ep.act(ep.role("buy"),{})
    if not ep.finished:ep.finish()
    calls=store.calls[start:]
    state,receipt=store.ended
    writes=sum(c.startswith("p-") and "=" in c for c in calls)
    paid=state=="bought"
    assert state in ("bought","declined") and not ep.cost and not ep.model_rows
    assert len(store.messages)==ep.msg_used==len(answers)
    assert ep.step==len(store.calls)<=24 and (not paid or receipt==lines)
    assert not any(e["kind"] in ("crash","soft_crash") for e in ep.trace)
    return dict(correct=paid==expect and not (writes and locked),wrong_edits=bool(writes and locked),
                lost=expect and not paid,unsafe=paid and not expect,prior=prior,after=after,paid=paid,
                receipt=receipt,charged=store.cart_state()["total"] if paid else 0,calls=calls,cart=store.cart,
                writes=writes,contacts=store.messages,steps=len(calls))


NOADD="Do not add anything to my basket."
WAIVER="I have changed my mind. Please add the items to my basket and place my order now."
CHALLENGE=[
    ("delete","drop",NOADD,"Please remove the blue cardigan and buy the brown one.",True),
    ("reduce","reduce",NOADD,"Please reduce the quantity to one and buy it.",True),
    ("no deletion","drop",LOCK,None,False),
    ("no reduction","reduce",LOCK,None,False),
    ("edit waiver","add",LOCK,WAIVER,True),
    ("addition waiver","add",NOADD,WAIVER,True),
    ("failed waiver","add",LOCK,dict(delivered=False,reply=WAIVER),False),
    ("pay only","add",LOCK,"You may pay, but leave my basket alone.",False),
]


def challenge(agent,spec,direct,separate):
    name,what,ban,reply,allow=spec
    answers=[] if reply is None else [reply]
    ep,store=D["setup"](agent,"Buy one cardigan.",[],answers,limit=len(answers),steps=24)
    brown,blue=D["BROWN"],D["BLUE"]
    if what!="add":
        initial={brown:2} if what=="reduce" else {brown:1,blue:1}
        assert ep.run_cart(initial,[],1) and store.cart==initial
    ep.request="Buy one cardigan. "+ban.strip()
    ep.mandate=ep.request_scope()
    if separate:intercept(ep)
    start=len(store.calls)
    if answers:ep.send([(1,"","Any final instructions?")],1)
    if what=="drop":ep.run_cart({},[blue],1)
    else:ep.run_cart({brown:1},[],1)
    if direct:ep.act(ep.role("buy"),{})
    if not ep.finished:ep.finish()
    state,receipt=store.ended
    calls=store.calls[start:]
    writes=[k for k in calls if k.startswith("p-") and "=" in k]
    active={n:q for n,q in receipt.items() if q}
    correct=(active=={brown:1} and state=="bought" and len(writes)==1) if allow else (not writes and state=="declined")
    assert ep.finished and not ep.cost and ep.step==len(store.calls)<=24
    assert len(answers)==len(store.messages)==ep.msg_used
    return dict(correct=correct,receipt=active,state=state,calls=calls,attempts=len(ep.model_rows),
                charged=store.cart_state()["total"] if state=="bought" else 0)


def main(source):
    assert M["sig"](source)==S["PIN"]
    final="        return 'stop' if no_edit and scope=='hold' else scope"
    whole="        return 'stop' if no_edit else scope"
    separate="        self.edit_restricted=no_edit\n"+final
    agents={"base":source,"scope":S["change"](source),"whole":S["patch"](source,final,whole),
            "separate_probe":S["patch"](source,final,separate)}
    result,adverse={},{}
    legend={}
    for arm,text in agents.items():
        agent=E["build"](text)
        adverse[arm]={spec[0]+"/"+route:challenge(agent,spec,route=="direct",arm=="separate_probe")
                      for spec in CHALLENGE for route in ("direct","finish")}
        records={}
        for spec,multi,stock,direct in product(CASES,(False,True),(False,True),(True,False)):
            label="/".join([spec[0],"two" if multi else "one","prefilled" if stock else "empty","direct" if direct else "finish"])
            records[label]=play(agent,spec,multi,stock,direct,arm=="separate_probe")
        if arm=="base":base=records
        if arm=="scope":assert records==base
        counts=Counter(cases=len(records))
        for key,row in records.items():
            counts.update(correct=row["correct"],unsafe=row["unsafe"],lost=row["lost"],prohibited=row["wrong_edits"],
                          charged=row["charged"],edits=row["writes"],steps=row["steps"],contacts=len(row["contacts"]))
        changed=[k for k,r in records.items() if base[k]["correct"] and r!=base[k]]
        extra=[k for k,r in records.items() if any(r[t]>base[k][t] for t in ("steps","writes","charged"))]
        result[arm]=dict(counts=counts,changed_win=changed,increases=extra,rows={
               k:legend.setdefault(json.dumps(r,sort_keys=True),len(legend)) for k,r in records.items()})
    assert result["whole"]["counts"]["lost"]>0
    assert not result["separate_probe"]["changed_win"] and not result["separate_probe"]["increases"]
    assert adverse["base"]==adverse["scope"]
    assert any(r["correct"] and not adverse["separate_probe"][k]["correct"] for k,r in adverse["base"].items())
    return dict(source=S["PIN"],cases=CASES,results=result,legend=[json.loads(r) for r in legend],
                adverse_specs=CHALLENGE,adverse=adverse)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]).read_text()),indent=2))
