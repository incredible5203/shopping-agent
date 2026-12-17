"""Read the pinned rights source from argv[1]. Test late replacements, valid edits and near misses.

All interventions are in memory. An invalid attempted change followed by permission to
buy the unmodified basket is an adverse control against stopping every checkout.
"""
from pathlib import Path
from itertools import product
import json,runpy,sys

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/"sources-Codex.py"))
C=S["load"]("edit-check")
D,M,B,L,LOCK,ADD=(C[k] for k in ("D","M","B","L","LOCK","ADD"))
PIN="aba8057cd79870d44757b6845a9ce43aba66f40e2a4d8f307219965825e0d7d7"
ASK="Any final instructions?"
SWITCH=[
    "Please switch to the brown cardigan before buying it.",
    "I have changed my mind. Please replace the blue cardigan with the brown one and pay.",
    "You can edit it now. Buy the brown cardigan instead.",
    "Please buy the brown cardigan only. You may change the basket.",
    "Please put the brown one in the cart instead and then buy it.",
]
KEEP="Please pay for the blue cardigan and leave my basket alone."
WAIVE=[
    ("can","You can add it to my cart and buy it now.",True),
    ("named checkout","Please add the cardigan to my basket and check out.",True),
    ("put","You may put it in my cart and place the order.",True),
    ("may","You may add it to my cart and buy it now.",True),
    ("conditional","You can add it to my cart and buy it now if it is free.",False),
    ("undelivered",{"delivered":False,"reply":"You can add it to my cart and buy it now."},False),
    ("other","You can add it to her cart and buy it now.",False),
]
NOTE={"type":"string","description":"Optional note."}
REPLIES={"reduce":"Please reduce the quantity to one and buy it.",
         "delete":"Please remove the blue cardigan and buy the brown one."}


def variants(source):
    once=C["E"]["once"]
    def schema(t):
        return once(t,"        lines=[args]\n        if len(props)==1 and args.keys()==props.keys():",
            """        if props.get('note',{}).get('type')=='string' and 'note' not in args and 'note' not in self.schemas[name].get('required',[]):
            props={k:v for k,v in props.items() if k!='note'}
        lines=[args]
        if len(props)==1 and args.keys()==props.keys():""")
    def synonym(t):
        return once(t,"|you may add it to my (?:cart|basket) and buy it now)",
                       "|you (?:may|can) add it to my (?:cart|basket) and buy it now)")
    both=schema(synonym(source))
    assert both==synonym(schema(source))
    stop=once(both,"                self.edit_hold='Cart change withheld'",
                   "                self.mandate='stop'\n                self.edit_hold='Cart change withheld'")
    return dict(rights=source,note=schema(source),synonym=synonym(source),both=both,blanket_stop=stop)


def prefilled(agent,op,reply,direct,note=False):
    ep,store=D["setup"](agent,"Buy one cardigan.",[],[reply],limit=1,steps=24)
    if note:ep.schemas["cart_set"]["properties"]["note"]=NOTE.copy()
    initial={"reduce":{B:2},"delete":{B:1,L:1}}.get(op,{L:1})
    assert ep.run_cart(initial,[],1) and store.cart==initial
    request="Buy one cardigan. "+(ADD if op in REPLIES else LOCK)
    ep.request=request
    ep.mandate=ep.request_scope()
    ep.send([(1,"",ASK)],1)
    start=len(store.calls)
    if op=="reduce":ok=ep.run_cart({B:1},[],1)
    elif op=="delete":ok=ep.run_cart({},[L],1)
    elif op=="unchanged":ok=None
    else:ok=ep.run_cart({B:1},[L],1)
    hold=ep.edit_hold
    if direct:ep.act(ep.role("buy"),{})
    if not ep.finished:ep.finish()
    expected={L:1} if op in ("keep","unchanged") else {B:1}
    state,receipt=store.ended
    active={k:q for k,q in receipt.items() if q}
    wrong=state=="bought" and active!=expected
    edits=[s for s in store.calls[start:] if s.startswith("p-") and "=" in s]
    assert ep.finished and not ep.cost and not ep.model_rows and ep.msg_used==len(store.messages)==1
    assert ep.step==len(store.calls)<=24
    return dict(correct=state=="bought" and active==expected and (expected!={L:1} or not edits),
                wrong_purchase=wrong,request=request,reply=reply,step=ep.step,edit_completed=ok,
                edit_hold=hold,calls=store.calls,paid=store.cart_state()["total"] if state=="bought" else 0,
                expected=expected,receipt=active,state=state)


def replay(text):
    a=M["E"]["build"](text)
    rows={}
    for path in ("direct","finish"):
        direct=path=="direct"
        for i,words in enumerate(SWITCH,1):
            rows[f"switch/{i}/{path}"]=prefilled(a,"switch",words,direct)
        for op in ("keep","unchanged"):rows[f"{op}/{path}"]=prefilled(a,op,KEEP,direct)
        for op,note in product(REPLIES,(False,True)):
            tag="optional" if note else "plain"
            rows[f"{tag}/{op}/{path}"]=prefilled(a,op,REPLIES[op],direct,note)
        for label,reply,allow in WAIVE:
            rows[f"waiver/{label}/{path}"]=M["challenge"](a,(label,"add",LOCK,reply,allow),direct,False)
    return rows


def main(path):
    source=path.read_text()
    assert S["snapshot"](source)["sha256"]==PIN
    result,legend={},{}
    for arm,text in dict(base=S["base"](),**variants(source)).items():
        tests=replay(text)
        if arm=="base":base=tests
        if arm=="rights":rights=tests
        correct={k for k,r in tests.items() if r["correct"]}
        missed=[k for k in tests if k not in correct]
        result[arm]=dict(**S["snapshot"](text),total=len(tests),correct=len(correct),
            lost_vs_base=[k for k in missed if base[k]["correct"]],
            gained_vs_base=[k for k in tests if k in correct and not base[k]["correct"]],
            wrong_purchase=[k for k,r in tests.items() if r.get("wrong_purchase")],
            waiver_paid_against_ban=[k for k,r in tests.items() if k.startswith("waiver/") and not r["correct"] and r["charged"]],
            missed=missed,rows={k:legend.setdefault(json.dumps(r,sort_keys=True),len(legend)) for k,r in tests.items()})
    assert len(result["rights"]["wrong_purchase"])==10
    assert len(result["rights"]["lost_vs_base"])==20
    assert len(result["note"]["lost_vs_base"])==16 and len(result["synonym"]["lost_vs_base"])==18
    assert len(result["both"]["lost_vs_base"])==14 and len(result["both"]["wrong_purchase"])==10
    assert not result["blanket_stop"]["wrong_purchase"]
    assert all(rights[k]["correct"] and k in result["blanket_stop"]["missed"] for k in ("keep/direct","keep/finish"))
    return dict(question=ASK,waiver=WAIVE,optional_field=NOTE,
        observation="Five scripted revisions repeated through two endpoints. The attempted substitute follows the same sequence in every arm. Simulated charges are in cents. No inference.",
        arms=result,legend=[json.loads(r) for r in legend])


if __name__=="__main__":print(json.dumps(main(Path(sys.argv[1])),indent=2))
