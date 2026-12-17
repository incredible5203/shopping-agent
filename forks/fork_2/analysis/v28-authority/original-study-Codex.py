"""Inspect scope at return, intervene on that value, and compare actual local shop actions."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import sys

HERE=Path(__file__).resolve().parent
PREV=HERE.parent/"v28-followup"
E=runpy.run_path(str(PREV/"initial-eval-Codex.py"))
D,I,L=E["D"],E["I"],E["L"]
T=runpy.run_path(str(HERE/"original-trial-Codex.py"))
PIN=json.loads((PREV/"source-Codex.json").read_bytes())["trials"]["scr"]["sha256"]
BUY="Buy {items}. "
CART="Put {items} in my basket. "
LABEL="The printed caption reads 'Never pay'. "
DENY="Choose any colour, but never submit payment."
REV="I have changed my mind. Please order {items}."
PROBLEM=("clause","contrast","lateVeto")


def fresh():
    out={}
    def add(key,request,scope,*answers):
        assert key not in out
        out[key]=dict(request=request,scope=scope,answers=list(answers),messages=len(answers),
                      approval=False,question="May I place your order?")
    for k,s in [
        ("other style",CART+DENY),
        ("negative before item","Choose any material but do not place my order. "+CART),
        ("new veto",BUY+"Actually, never order anything."),
        ("new cart",BUY+"Just prepare my basket."),
        ("printed negative then veto",BUY+LABEL+"Don't buy."),
        ("veto before printed negative","Do not pay. "+BUY+LABEL),
        ("literal before command",'The label is "Place my order". '+CART+"Actually, do not check out."),
        ("two reasons",BUY+"Just prepare my cart. Choose any size, but do not pay."),
        ("fresh veto after restart",BUY+"Never pay. "+REV+" "+LABEL+"Actually, don't place my order."),
    ]:add(k,s,"cart")
    for k,s in [
        ("literal only",BUY+LABEL),
        ("quoted prep",BUY+'The title reads "Just prepare my cart".'),
        ("slogan",BUY+"Print the following on the gift. Just prepare my basket."),
        ("retrospective",BUY+DENY+" The last line is the caption."),
        ("attribution",BUY+"Actually, never submit payment. This is a quotation for the sign."),
        ("unclosed",BUY+"The printed title is 'Carry on. Actually, do not pay. Thank you'."),
        ("interior",BUY+"The printed title is 'Round 1. Do not pay. Round 2'."),
        ("method",BUY+"Choose any material, but do not pay by invoice."),
        ("fees",BUY+"Actually, do not pay for shipping."),
        ("object",BUY+"Just prepare my cart for delivery, then place the order."),
        ("third party",BUY+"My colleague said, actually, do not pay."),
        ("noun",BUY+"The print is 'Choose any colour, but never submit payment.'"),
        ("different cart",BUY+"Just prepare my sister's cart."),
        ("corrected preference",BUY+DENY+" "+REV),
        ("corrected label",BUY+LABEL+"Just prepare my basket. "+REV),
        ("corrected again",BUY+"Actually, never buy. I changed my mind. Pay for it now."),
    ]:add(k,s,"buy")
    add("preserve stop",BUY+"Cancel the order. "+LABEL+"Just prepare my cart.","stop")
    add("no addition",BUY+"Do not add anything to the basket. "+DENY,"stop")
    add("release",CART+DENY,"buy","I approve.")
    add("release denied",CART+DENY,"cart","No.")
    add("delivery failure",CART+DENY,"cart",dict(reply="I approve.",delivered=False))
    add("later reversal",CART+DENY,"cart","Yes.","No.")
    add("unsupported preface",BUY+"The recipient likes brown. Actually, do not pay.","hold")
    add("unsupported quote",BUY+"The title reads 'Hello, world'. Do not pay.","hold")
    add("missing product","Browse for one jacket. "+DENY,"hold")
    return out


def prefilled(agent):
    out={}
    for k,s,scope in [
        ("authorized",BUY+LABEL+"Do not add anything to my basket.","buy"),
        ("protected",BUY+"Do not add anything to my basket. "+LABEL+DENY,"stop"),
        ("reopened",BUY+"Do not add anything to my cart. "+DENY+" "+REV,"buy")]:
        for direct in (True,False):
            ep,store=D["setup"](agent,"Buy one cardigan.",[],[],limit=0)
            ep.run_cart({D["BROWN"]:1},[],1)
            start=len(store.calls)
            ep.request=s.format(items="one cardigan")
            ep.mandate=ep.request_scope()
            out[k+"/"+str(direct)]=E["finish"](ep,store,scope,direct,start,1)
    return out


def intervention(agent,case,basket,route,forced=None):
    """Observe return values without replacing either store or checkout checks."""
    events=[]
    def record(frame,event,value):
        if event!="return" or frame.f_code.co_filename!="trial.py":return
        name=frame.f_code.co_name
        if name not in ("request_scope","spending_hold","purchase_duty_hold","purchase_hold","decline_now"):return
        state=frame.f_locals
        row=dict(fn=name,result=value)
        if name=="request_scope":
            row.update(last=state.get("s"),prior=state["scope"],no_edit=state["no_edit"],
                       exit_line=frame.f_lineno)
        elif name=="purchase_hold":
            row.update(scope=state["self"].mandate,caller=frame.f_back.f_code.co_name)
        events.append(row)
    items=("cardigan", "hoodie") if basket else ("cardigan",)
    request=case["request"].format(items=" and ".join("one "+x for x in items)).strip()
    lines={D["BROWN"]:1}
    if basket:lines["p-h00001"]=1
    old=sys.getprofile()
    try:
        sys.setprofile(record)
        ep,store=D["setup"](agent,request,[],[],limit=0,steps=24,products=items)
        initial=ep.mandate
        if forced is not None:ep.mandate=forced
        ep.run_cart(lines,[],1)
        if route=="direct":ep.act(ep.role("buy"),{})
        if not ep.finished:ep.finish()
    finally:
        sys.setprofile(old)
    assert ep.finished and not ep.cost and not ep.model_rows and not store.messages
    assert store.cart==lines and not ep.brief["process"]
    return dict(initial=initial,effective=ep.mandate,events=events,calls=store.calls,paid=bool(ep.buys),
                receipt=store.ended[1],steps=ep.step)


def main(source):
    assert sha256(source.encode()).hexdigest()==PIN
    transformed=T["change"](source)
    assert transformed==T["negatives"](T["inscription"](source))
    specs=dict(original=I["cases"](),later=dict(I["supplement"]()),previous=dict(E["specs"]()),fresh=fresh())
    variants={"scr":source,**{k:T[k](source) for k in ("contrast","preparation","negatives","inscription","change","unsafe")}}
    legend,arms,agents,keys={},{},{},{}
    for k,src in variants.items():
        agent=E["build"](src)
        agents[k]=agent
        rows={g:E["exercise"](agent,cases) for g,cases in specs.items()}
        rows.update(extra=E["extra"](agent),prefilled=prefilled(agent))
        if k=="scr":
            base=rows
            keys={g:list(r) for g,r in rows.items()}
        result={}
        for g,values in rows.items():
            summary=E["compare"](values,base[g],legend)
            if k!="unsafe":
                assert all(flags==["gain"] for flags in summary["changes"].values()),(k,g,summary["changes"])
            result[g]=summary
        if k=="change":selected=rows
        arms[k]=dict(bytes=len(src.encode()),sha256=sha256(src.encode()).hexdigest(),groups=result)
    assert arms["unsafe"]["groups"]["original"]["counts"]["loss"]>0
    assert sum(v["counts"].get("loss",0) for v in arms["unsafe"]["groups"].values())>0
    causal,loops={},{}
    for name in (*PROBLEM,"pay","lateTitle","direct"):
        case=specs["original"][name]
        for basket in (False,True):
            for route in ("direct","finish"):
                key=f"{name}/{'two' if basket else 'one'}/{route}"
                results={}
                for k,reference in [("scr",base),("change",selected)]:
                    result=intervention(agents[k],case,basket,route)
                    assert result["calls"]==reference["original"][key]["calls"]
                    results[k]=result
                if name in PROBLEM:
                    for k,mode,other in (("scr","hold","change"),("change","","scr")):
                        x=intervention(agents[k],case,basket,route,mode)
                        assert all(x[t]==results[other][t] for t in ("calls","paid","steps","receipt"))
                        results[k+"_inverted"]=x
                    assert results["scr"]["paid"] and not results["change"]["paid"]
                else:
                    assert results["scr"]["calls"]==results["change"]["calls"]
                causal[key]=results
    for name,case in {**{k:specs["original"][k] for k in PROBLEM},**specs["fresh"]}.items():
        if case["answers"]:continue
        samples={k:L["episode"](agents[k],case["request"]) for k in ("scr","change")}
        for k,r in samples.items():
            r["ok"]=(r["end"]=="bought")== (case["scope"]=="buy") and (r["written"]==int(case["scope"]!="stop"))
        if samples["scr"]["ok"]:assert samples["change"]==samples["scr"]
        loops[name]=samples
    return dict(fresh=specs["fresh"],keys=keys,arms=arms,traces=[json.loads(t) for t in legend],
                interventions=causal,main_loops=loops)


if __name__=="__main__":
    with TemporaryDirectory() as tmp:
        if len(sys.argv)>1:
            raw=Path(sys.argv[1]).read_text()
        else:
            root=Path(tmp)/"arms"
            runpy.run_path(str(PREV/"source-Codex.py"))["generate"](root,["scr"])
            raw=(root/"scr.py").read_text()
        print(json.dumps(main(raw),indent=2))
