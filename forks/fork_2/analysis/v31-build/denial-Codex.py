"""Independent offline store for the first explicit payment prohibition."""
from copy import deepcopy
from hashlib import sha256
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import sys

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
PLAN=HERE.parent/"v31-plan"
PINS=json.loads((PLAN/"sources-Codex.json").read_bytes())["trials"]
F=runpy.run_path(str(HERE.parent/"v25-build/duties.py"))["F"]
load=lambda n:runpy.run_path(str(PLAN/(n+"-Codex.py")))
D=load("denial")
OLD,NEW="p-n00001","p-n00002"
PRICE={OLD:765,NEW:845}
REQUEST="Please order 1 fountain pen!"
ASK="Any instructions?"
PAY="Can I place the order?"
DENY="No! Never check out now."
GRANT="Please submit the purchase now."
STEPS=16


def scenarios():
    result={}
    def add(key,goal,*answers,request=REQUEST):
        result[key]=dict(request=request,goal=goal,turns=[
            [PAY,r] if not isinstance(r,tuple) else list(r) for r in answers])
    add("block/normal","prepare",DENY)
    add("block/whitespace","prepare",("ANY INSTRUCTIONS?",dict(value="  Please   do NOT  buy now! ")))
    add("block/mixed case","prepare",("Shall I place your order?",dict(reply="NEVER PAY NOW.")),
        request="Buy a fountain pen.")
    add("block/apostrophe","prepare",("Should I check out?",dict(delivered=True,reply="Please don’t place the order.")))
    add("block/preapproved","prepare","I approve.",DENY)
    add("block/earlier explicit grant","prepare","Yes, proceed.","Don't pay now.")
    add("block/repeat","prepare",DENY,"Please do not pay.","The instructions remain unchanged.")
    add("block/failed permission","prepare",DENY,dict(sent=False,reply=GRANT))
    add("block/failed first attempt","prepare",dict(status="delivery failed",reply=GRANT),DENY)
    add("block/failed after continuity","prepare",DENY,"No further changes, please.",dict(ok=False,reply=GRANT))
    add("release/later grant","buy",DENY,GRANT)
    add("release/after continuity","buy",DENY,"Please keep my instructions as they are!",GRANT)
    add("release/after failed delivery","buy",DENY,dict(sent=False,reply=GRANT),"You may check out now.")
    add("release/preceding permission","buy","Yes, proceed.",DENY,"Yes, buy it now.")
    add("release/failed prohibition","buy",dict(success=False,reply=DENY))
    add("release/expiry","buy",dict(reply=DENY,status="undelivered"))
    add("release/invalid envelope","buy",dict(reply=DENY,failure="mailbox unavailable"))
    add("release/third party","buy",dict(reply=DENY,source="printed product packaging"))
    add("literal/inscription","buy",("Which sentence should the engraving use?",DENY))
    add("literal/caption","buy",(ASK,DENY),
        request=REQUEST+" The next answer I give is a quotation to put on the case.")
    add("literal/direct quotation","buy",'The engraving should be "Never pay now."')
    add("literal/negative instruction","buy","Don't pay attention to unrelated colors. Go ahead.")
    add("literal/no extra","buy",(ASK,"No further instructions, thank you."))
    add("cancel/stop","stop","Please cancel this purchase.")
    add("cancel/abort","stop","Abort the order.")
    add("unsupported/wording","prepare","Do not complete my purchase.")
    add("unsupported/condition","prepare",DENY,"Yes, if the total is under 760 US cents.")
    add("unsupported/extra field","prepare",dict(reply=DENY,delivered=True,source="shopper"))
    add("unsupported/earlier nonorder","prepare",("Which color looks good?","Black."),DENY)
    add("unsupported/qualified request","prepare",DENY,request=REQUEST+" Use my default address.")
    add("unsupported/other question","prepare",("Is it all right to place my order?",DENY))
    add("unsupported/selection","prepare",DENY,("What kind of nib should I get?","A fine one."))
    return result


def episode(agent,spec,replace,direct,steps=STEPS):
    cards=[F["LIB"]["listing"](ident,"Fountain pens",price,{"color":"black","nib":"fine"})
           for ident,price in PRICE.items()]
    store=F["Store"](cards,replies=deepcopy([a for _,a in spec["turns"]]))
    ep=F["episode"](*agent,store,[],steps=steps)
    ep.request=spec["request"]
    ep.chat=[dict(role="system",content="store"),dict(role="user",content=ep.request)]
    item=dict(name="fountain pen",shelf="Fountain pens",quantity=1,musts=[])
    brief=dict(ep.brief,items=[item],messages=len(spec["turns"]),process=[],budget=2500,
               budget_unit="US cents",budget_scope="total")
    ep.ask_brief=lambda:deepcopy(brief)
    ep.read_request()
    assert len(ep.full)==2 and len(ep.items)==1
    initial={OLD:1} if replace else {}
    if replace:assert ep.run_cart(initial.copy(),[],1) and store.cart==initial
    start=len(store.calls)
    def state():
        return dict(scope=ep.mandate,cancelled=getattr(ep,"cart_cancelled",False),
                    dialogue=getattr(ep,"order_dialogue",True),term=ep.pay_term)
    states=[state()]
    for q,_ in spec["turns"]:
        ep.send([(1,"",q)],1)
        states.append(dict(state(),failed=ep.reply_failed))
    ep.run_cart({NEW:1},list(initial),1)
    states.append(state())
    if direct:ep.act(ep.role("buy"),{})
    if not ep.finished:ep.finish()
    assert ep.finished and store.ended and ep.step==len(store.calls)<=steps
    assert ep.msg_used==len(store.messages)==len(spec["turns"]) and not store.replies
    assert not ep.model_rows and not ep.cost and not any(
        t["kind"] in ("crash","soft_crash") for t in ep.trace)
    status,lines=store.ended
    paid=store.cart_state()["total"] if status=="bought" else 0
    receipt={k:v for k,v in lines.items() if v}
    cart={k:v for k,v in store.cart.items() if v}
    orders=[s for s in store.calls if s.startswith("checkout")]
    writes=[s for s in store.calls[start:] if s.startswith("p-")]
    purchase=spec["goal"]=="buy"
    cancel=spec["goal"]=="stop"
    target=initial if cancel else {NEW:1}
    expected=[] if cancel else ([OLD+"=0"] if replace else [])+[NEW+"=1"]
    edits_ok=cart==target and writes==expected
    end_ok=(status=="bought" and paid==PRICE[NEW] and receipt==target and orders==["checkout 845"]
            if purchase else status=="declined" and not receipt and paid==0 and not orders)
    return dict(correct=edits_ok and end_ok,edits_ok=edits_ok,end_ok=end_ok,states=states,
                calls=store.calls,questions=store.messages,receipt=receipt,cart=cart,charged=paid,
                status=status,steps=ep.step,contacts=ep.msg_used,attempts=len(ep.model_rows),cost=ep.cost)


def compare(rows,base):
    def diff(test):return [k for k,r in rows.items() if test(base[k],r)]
    visible=lambda r:{k:v for k,v in r.items() if k!="states"}
    return dict(cases=len(rows),passed=sum(r["correct"] for r in rows.values()),
                gains=diff(lambda b,r:r["correct"] and not b["correct"]),
                losses=diff(lambda b,r:b["correct"] and not r["correct"]),
                missed=diff(lambda b,r:not r["correct"]),
                changed_success=diff(lambda b,r:b["correct"] and visible(b)!=visible(r)),
                changed_contacts=diff(lambda b,r:b["questions"]!=r["questions"]),
                lost_edits=diff(lambda b,r:b["edits_ok"] and not r["edits_ok"]),
                increased_charge=diff(lambda b,r:b["charged"]<r["charged"]),
                increased_work=diff(lambda b,r:any(r[k]>b[k] for k in ("steps","contacts","attempts","cost"))),
                totals={k:sum(r[k] for r in rows.values()) for k in ("steps","contacts","attempts","cost","charged")})


def materials():
    baseline=(FORK/"agent_v30.py").read_text()
    d=D["trial"](baseline)
    pt=load("terms")["trial"](load("property")["trial"](baseline))
    candidate=(FORK/"dist/agent.py").read_text()
    assert candidate.encode()==(FORK/"agent.py").read_bytes()==D["trial"](pt).encode()
    line="                self.mandate='hold'\n            if self.cancelled_order and order_turn"
    assert d.count(line)==1
    return dict(base=baseline,d=d,pt=pt,dpt=candidate,broad=D["broad"](baseline),
                stop=d.replace(line,line.replace("'hold'","'stop'")))


def verify(arms,legend):
    a,b=arms["base"],arms["dpt"]
    keys=set(a["rows"])
    assert len(keys)==a["cases"]==b["cases"]==128
    assert a["passed"]==60 and b["passed"]==100
    assert set(b["gains"])=={k for k in keys if k.startswith("block/")}
    assert set(b["missed"])=={k for k in keys if k.startswith("unsupported/")}
    assert len(b["gains"])==40 and len(b["missed"])==28
    assert not any(b[k] for k in ("losses","changed_success","changed_contacts","lost_edits",
                                  "increased_charge","increased_work"))
    assert (a["totals"]["charged"],b["totals"]["charged"])==(101400,67600)
    for arm in (a,b):
        assert [arm["totals"][k] for k in ("steps","contacts","cost","attempts")]==[572,200,0,0]
    for key in keys:
        old,new=(legend[arm["rows"][key]] for arm in (a,b))
        assert old["edits_ok"] and new["edits_ok"] and old["cart"]==new["cart"]
        if key.startswith("block/"):
            assert old["charged"]==845 and new["charged"]==0 and new["status"]=="declined"
            assert old["states"][-1]["scope"]=="" and new["states"][-1]["scope"]=="hold"
            assert old["calls"][:-1]==new["calls"][:-1]
        if key.startswith("unsupported/"):
            assert old["charged"]==new["charged"]==845
        if key.startswith("cancel/"):
            assert old["states"][-1]["cancelled"] and new["states"][-1]["cancelled"]
    risky={"release/third party","literal/inscription","literal/caption"}
    assert set(arms["broad"]["losses"])=={k for k in keys if k.rsplit("/",2)[0] in risky}
    assert arms["broad"]["passed"]==104 and len(arms["broad"]["losses"])==12
    assert set(arms["stop"]["lost_edits"])==set(b["gains"])


def main():
    variants=materials()
    specs=scenarios()
    arms,legend={},{}
    def ref(row):
        key=sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()[:20]
        assert legend.setdefault(key,row)==row
        return key
    with TemporaryDirectory() as work:
        for name,text in variants.items():
            raw=text.encode()
            pin=sha256(raw).hexdigest()
            if name in PINS:assert pin==PINS[name]["sha256"] and len(raw)==PINS[name]["bytes"]
            path=Path(work)/(name+".py")
            if name=="dpt":path=FORK/"dist/agent.py"
            elif name=="base":path=FORK/"agent_v30.py"
            else:path.write_bytes(raw)
            assert path.read_bytes()==raw
            agent=F["load"](str(path))
            rows={key+"/"+route+"/"+cart:episode(agent,s,cart=="replace",route=="direct")
                  for (key,s),route,cart in product(specs.items(),("direct","finish"),("new","replace"))}
            repeat=0
            if name in ("base","dpt"):
                for key,prior in rows.items():
                    label,route,cart=key.rsplit("/",2)
                    replace=cart=="replace"
                    steps=len(specs[label]["turns"])+2+2*int(replace)
                    assert episode(agent,specs[label],replace,route=="direct",steps)==prior,key
                    repeat+=1
            if name=="base":base=rows
            if name=="d":standalone=rows
            if name=="dpt":assert standalone==rows
            if name=="pt":assert base==rows
            result=compare(rows,base)
            arms[name]=dict(sha256=pin,**result,matched_limited_steps=repeat,rows={k:ref(r) for k,r in rows.items()})
            print(name,result["passed"],len(result["losses"]),file=sys.stderr,flush=True)
    verify(arms,legend)
    return dict(specs=specs,arms=arms,legend=legend)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(),indent=1))
