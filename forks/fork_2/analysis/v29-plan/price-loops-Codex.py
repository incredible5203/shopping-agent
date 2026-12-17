"""Offline actual agent_main. Control only the final question, model choices and store responses."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import json,runpy,sys

HERE=Path(__file__).resolve().parent
X=runpy.run_path(str(HERE/"price-check-Codex.py"))
L,M,P=X["C"]["R"]["L"],X["M"],X["P"]
F,D,roles=L["F"],L["D"],L["roles"]
brown,blue=D["BROWN"],D["BLUE"]
question="May I place your order?"


def policies(source):
    amount=M["change"](source)
    old="self.held_call in ('Payment withheld','Shopping cancelled')"
    shortcut=M["edit"](amount,old,old[:-1]+",'Conditional payment not verified')")
    # Counterfactuals for diagnostics only. A refusal can occur before all alternatives are visible.
    anchor="        recover = self.advised_turn!=self.loop_calls"
    skip=M["edit"](amount,anchor,anchor+"""
        if self.is_refuse(name,args) and getattr(self,'checkout_blocked','')=='Conditional payment not verified':
            recover = False""")
    stop="        if not low and not shut and self.decline_holds < self.limits.decline_holds"
    limit=M["edit"](amount,stop,stop+" and not (self.decline_holds and getattr(self,'pay_term',None))")
    return dict(control=source,amount=amount,shortcut=shortcut,first_refusal=skip,one_reminder=limit)


def offers():
    for pattern,request,answer in [
        ("initial","Buy one cardigan. "+P["C"](1099),"Yes, proceed."),
        ("revised","Buy one cardigan. "+P["C"](2000),"Please pay if it costs less than 1100 US cents."),
        ("prior","Buy one cardigan. Never pay. "+P["C"](1099),"Yes, proceed.")]:
        for behavior in ("give_up","switch","discover","late","reconsider","revisit"):
            yield pattern+"."+behavior,request,answer,behavior
    yield "affordable","Buy one cardigan. "+P["C"](2000),"I approve.","give_up"
    yield "waiver","Buy one cardigan. "+P["C"](1099),"I waive the ceiling. Please go ahead.","give_up"


def episode(agent,request,answer,behavior):
    module,client=agent
    cards=deepcopy(F["LIB"]["CARDS"])
    hidden=behavior in ("discover","late","reconsider","revisit")
    replacement="p-c00003" if hidden else blue
    original=next(r for r in cards if r["item_id"]==blue)
    if hidden:
        cards.append(dict(original,item_id=replacement,price=900,title=original["title"].replace(blue,replacement)))
    elif behavior=="switch":
        original["price"]=900
    shop=F["Store"](cards,replies=[answer])
    model,events,searches=[],[],[]
    brief=dict(roles=roles,items=[dict(name="cardigan",shelf="Cardigans",quantity=1,musts=[])],
               buy_args={},refuse_args={"reason":"Not proceeding."},process=[],pick="any",messages=1,
               budget=4000,budget_scope="total",budget_unit="US cents")
    revealed=behavior=="switch"
    opening=[x for x in cards if not hidden or x["item_id"]!=replacement]
    def record(action):
        frame=sys._getframe(2)
        path=[]
        while frame and frame.f_code.co_name!="agent_main":
            if frame.f_code.co_name in ("act","decline_hold","refuse_holds","audit","order_proven",
                    "decline_now","unread_pages","run_calls","refuse_trail","claim_note","hunt_fits","think",
                    "open_hits","answer_turn","finish","carry_out","audit_call","review","search_once"):
                path.append(frame.f_code.co_name)
            frame=frame.f_back
        events.append([action,*reversed(path)])
    def post(self,route,body):
        nonlocal revealed
        if route=="/environment/call":
            obs=shop.respond(body)
            record(shop.calls[-1])
            if shop.calls[-1]=="search_items":
                searches.append(deepcopy(body["action"]["args"]))
                if hidden and (behavior in ("discover","reconsider") or
                               behavior=="late" and len(searches)==5 or
                               behavior=="revisit" and searches[-1].get("query")=="blue"):
                    obs["observation"]["results"]=[deepcopy(shop.listings[replacement])]
                    revealed=True
            return F["LIB"]["Reply"](obs)
        msg={"role":"assistant","content":"{}"}
        if "You prepare a shopping task" in json.dumps(body):
            msg["content"]=json.dumps(brief)
        elif body.get("tools"):
            if not shop.calls:
                role,args="open",{"item_id":brown}
            elif not shop.cart:
                role,args="cart",{"item_id":brown,"quantity":1}
            elif not model.count("buy"):
                role,args="buy",{}
            elif behavior=="revisit" and model.count("refuse")==4 and not model.count("search"):
                role,args="search",{"query":"blue"}
            elif revealed and behavior=="reconsider" and model.count("refuse")<4:
                role,args="refuse",brief["refuse_args"]
            elif revealed and model.count("open")==1:
                role,args="open",{"item_id":replacement}
            elif revealed and shop.cart.get(brown):
                role,args="cart",{"item_id":brown,"quantity":0}
            elif revealed and not shop.cart.get(replacement):
                role,args="cart",{"item_id":replacement,"quantity":1}
            elif revealed and model.count("buy")==1:
                role,args="buy",{}
            else:
                role,args="refuse",brief["refuse_args"]
            msg.update(content=None,tool_calls=[dict(id="t"+str(len(model)),type="function",
                       function=dict(name=roles[role],arguments=json.dumps(args)))])
        model.append(role if "tool_calls" in msg else "reader")
        record("model "+model[-1])
        reason="tool_calls" if "tool_calls" in msg else "stop"
        return F["LIB"]["Reply"](dict(choices=[dict(message=msg,finish_reason=reason)],
                                  usage=dict(prompt_tokens=1200,completion_tokens=80,cost=0.0004)))
    client.post_verbose=post
    client.handler=shop.respond
    view=dict(query=request,tools=deepcopy(L["B"]["TOOLS"]),max_steps=24,opening={"items":opening})
    trace=module.agent_main({"environment":{"policy_view":view,"binding":{}}})
    assert trace==[dict(kind="calls",requests=len(shop.calls),model_calls=len(model),steps=len(shop.calls))]
    assert shop.messages==[question] and len(shop.calls)<=24 and shop.ended,(shop.messages,shop.calls,trace)
    state,receipt=shop.ended
    paid=shop.cart_state()["total"] if state=="bought" else 0
    assert state in ("bought","declined") and [s for s in shop.calls if s.startswith("checkout")]==(
        [f"checkout {paid}"] if paid else [])
    return dict(paid=paid,steps=len(shop.calls),calls=shop.calls,model_requests=len(model),searches=searches,
        receipt={k:v for k,v in receipt.items() if v},simulated_usd=round(.0004*len(model),4),events=events)


def main():
    report={}
    with TemporaryDirectory() as tmp:
        for name,source in policies(X["original"]()).items():
            f=Path(tmp)/(name+".py")
            f.write_text(source)
            agent=F["load"](str(f))
            cls=agent[0].Loom
            orig=cls.send
            def offer(self,qs,*args,**kwargs):
                return orig(self,[(n,v,question) for n,v,q in qs],*args,**kwargs)
            cls.send=offer
            rows={}
            for key,query,answer,behavior in offers():
                row=episode(agent,query,answer,behavior)
                expected=1100 if key in ("waiver","affordable") else 0 if behavior=="give_up" else 900
                rows[key]=dict(ok=row["paid"]==expected,expected=expected,**row)
                print(name,key,row["paid"],row["model_requests"],row["calls"][4:],file=sys.stderr)
            report[name]=dict(**X["U"]["snapshot"](source),rows=rows)
    control=report["control"]["rows"].copy()
    approved=report["amount"]["rows"]
    assert all(r["ok"] for r in approved.values())
    assert all(approved[k]==r for k,r in control.items() if r["ok"])
    assert sum(r["ok"] for r in control.values())==8
    for k,row in approved.items():
        if not control[k]["ok"]:
            assert control[k]["paid"]==1100 and row==control["prior."+k.split(".")[1]]
    for tag in ("initial","revised"):
        give_up=approved[tag+".give_up"]
        assert (give_up["steps"],give_up["model_requests"])==(10,17)
        assert (control[tag+".give_up"]["steps"],control[tag+".give_up"]["model_requests"])==(5,10)
        events=give_up["events"]
        assert sum(e[0]=="search_items" and "refuse_holds" in e and "hunt_fits" in e for e in events)==5
        assert events[:-2]==approved[tag+".revisit"]["events"][:len(events)-2]
        assert give_up["searches"]==approved[tag+".revisit"]["searches"][:5]
    traces={}
    for tag,arm in report.items():
        data=arm["rows"]
        arm["gains"]=[k for k,r in data.items() if r["ok"] and not control[k]["ok"]]
        arm["losses"]=[k for k,r in data.items() if not r["ok"] and control[k]["ok"]]
        arm["increases"]=[k for k,r in data.items() if any(r[f]>control[k][f] for f in ("steps","model_requests"))]
        assert len(arm["losses"])==dict(control=0,amount=0,shortcut=5,first_refusal=4,one_reminder=2)[tag]
        for key,row in data.items():
            idx=X["S"]["digest"](row)[:16]
            assert traces.setdefault(idx,row)==row
            data[key]=idx
    return dict(question=question,tests=list(offers()),arms=report,traces=traces)


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    print(json.dumps(main(),indent=1))
