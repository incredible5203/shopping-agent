"""Exercise changed paths via the actual entry point, with only model and store transports scripted."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import runpy,sys,json
HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/"structure-Codex.py"))
L=runpy.run_path(str(HERE.parent/"v29-review/loops-Codex.py"))
F,roles,B=L["F"],L["roles"],"p-c00002"

BUY="Buy one cardigan."
HOLD=BUY+" Wait for my approval."
LIMIT=BUY+" Do not check out if the total exceeds "
ASK="Any final instructions?"
PAY="May I place your order?"
SAME="No changes."
STRICT="Yes, if the total is under 1100 US cents."
EQUAL="Yes, if the total is at most 1100 US cents."
CASES={
    "new refusal":(BUY,["Please do not pay."],False,False),
    "preserve restriction":(HOLD,[SAME],False,False),
    "prior strict":(HOLD,[STRICT],False,False),
    "prior inclusive":(HOLD,[EQUAL],False,True),
    "late strict":(HOLD,[SAME,STRICT],False,False),
    "late inclusive":(HOLD,[SAME,EQUAL],False,True),
    "late grant":(HOLD,[SAME,"I approve."],False,True),
    "release":(HOLD,["Yes, proceed."],False,True),
    "preexisting cap":(LIMIT+"1099 US cents.",[SAME],False,False),
    "ordinary":(BUY,[SAME],False,True),
    "unsolicited refusal":(BUY,["Please do not pay."],None,False),
    "unsolicited limit":(HOLD,[STRICT],None,False),
    "automatic accepted":(BUY,[SAME],None,True),
    "automatic cap":(LIMIT+"1099 US cents.",[SAME],None,False),
    "ordinary choice":(BUY,["Brown, please."],True,True),
    "held choice":(HOLD,["I prefer brown."],True,False),
    "held ordinal":(HOLD,["The first one."],True,False),
    "choice and grant":(HOLD,["Brown please. You may pay now."],True,True),
}


def one(agent,spec):
    module,client=agent
    query,replies,choice,allowed=spec
    cards=deepcopy(F["LIB"]["CARDS"])
    items=[dict(name="cardigan",shelf="Cardigans",quantity=1,musts=[])]
    duty="Ask which color I prefer for the cardigan."
    process=[dict(when="choose",step=duty,messages=1)] if choice else [dict(when="order",step="Ask the shopper for final instructions.",messages=len(replies))]
    if choice is None:process=[]
    shop=F["Store"](cards,replies=deepcopy(replies))
    brief=dict(roles=roles,items=items,buy_args={},refuse_args={"reason":"Not proceeding."},process=process,
               pick="any",messages=len(replies),budget=4000,budget_scope="total",budget_unit="US cents")
    scripted=[("open",{"item_id":B})]
    if choice:scripted.insert(0,("search",{"query":"cardigan"}))
    if choice is None:scripted.append(("ask",{"text":ASK}))
    scripted.extend([("cart",{"item_id":B,"quantity":1})]*2+[("buy",{})])
    model=[]
    def post(self,route,body):
        if route=="/environment/call":
            response=shop.respond(body)
            if body["action"]["name"]==roles["search"]:
                response["observation"]={"results":deepcopy(cards),"count":len(cards)}
            return F["LIB"]["Reply"](response)
        msg={"role":"assistant","content":"{}"}
        role="reader"
        if "You prepare a shopping task" in json.dumps(body):
            msg["content"]=json.dumps(brief)
        elif "A store tool returned the result below" in json.dumps(body):
            msg["content"]=json.dumps(dict(rows="results",count="count",price="price",stock="in_stock"))
        elif "STEPS DUE NOW" in json.dumps(body):
            role="gate"
            if len(shop.messages)<len(replies):
                msg["content"]=json.dumps(dict(call=dict(tool=roles["ask"],args=dict(text=PAY if len(replies)==1 else [ASK,PAY][len(shop.messages)]))))
        elif body.get("tools"):
            role,args=scripted.pop(0) if scripted else ("refuse",brief["refuse_args"])
            msg.update(content=None,tool_calls=[dict(id="r"+str(len(model)),type="function",
                       function=dict(name=roles[role],arguments=json.dumps(args)))])
        model.append(role)
        return F["LIB"]["Reply"](dict(choices=[dict(message=msg,finish_reason="tool_calls" if "tool_calls" in msg else "stop")],
              usage=dict(prompt_tokens=1200,completion_tokens=80,cost=0.0004)))
    client.post_verbose=post
    client.handler=shop.respond
    view=dict(query=query,tools=deepcopy(L["L"]["L"]["B"]["TOOLS"]),max_steps=24,opening={"items":cards})
    hits=Counter()
    chains={}
    def watch(frame,event,arg):
        name=frame.f_code.co_qualname
        if name not in ("Request.record_spending","Request.same_instruction","Interview.note_reply",
                        "Interview.offer_choices","Interview.note_reply.<locals>.<genexpr>"):return
        line=frame.f_lineno
        target=None
        if event=="line":
            target={7976:"snapshot",8014:"restore",8664:"hold",8639:"condition",8645:"continuity",2590:"cap gate"}.get(line)
        if event=="return" and name=="Request.same_instruction":
            target=frame.f_back.f_code.co_qualname+(" explicit" if arg else " other")
        if target:
            hits[target]+=1
            if target not in chains:
                path=[]
                cursor=frame
                while cursor is not None:
                    path.append(cursor.f_code.co_qualname)
                    if cursor.f_code is module.agent_main.__code__:break
                    cursor=cursor.f_back
                assert cursor is not None
                chains[target]=path[::-1]
        return watch
    old=sys.gettrace()
    try:
        if hasattr(module.Request,"same_instruction"):sys.settrace(watch)
        out=module.agent_main({"environment":{"policy_view":view,"binding":{}}})
    finally:
        sys.settrace(old)
    assert shop.ended and len(shop.calls)<=24 and len(shop.messages)==len(replies)
    assert out==[dict(kind="calls",requests=len(shop.calls),model_calls=len(model),steps=len(shop.calls))]
    status,receipt=shop.ended
    result=dict(calls=shop.calls,contacts=shop.messages,cart=shop.cart,receipt=receipt,status=status,
                charged=shop.cart_state()["total"] if status=="bought" else 0,
                steps=len(shop.calls),model=model,simulated_usd=round(len(model)*.0004,4))
    return dict(result=result,hits=hits,chains=chains)


def main():
    S["installed"]()
    results={}
    for arm,path in (("v30","agent_v30.py"),("installed","dist/agent.py")):
        agent=F["load"](str(S["FORK"]/path))
        results[arm]={k:one(agent,spec) for k,spec in CASES.items()}
    old,new=results.values()
    gained,lost,more,remaining=[],[],[],[]
    counts=Counter()
    for key,(_,replies,mode,allowed) in CASES.items():
        prev=old[key]["result"]
        now=new[key]["result"]
        for r in (prev,now):
            assert r["cart"]=={B:1}
            assert r["receipt"]==({B:1} if r["charged"] else {})
            assert (r["status"],r["charged"]) in {("bought",1100),("declined",0)}
            assert [s for s in r["calls"] if s.startswith("checkout")]==(["checkout 1100"] if r["charged"] else [])
            if mode is None:
                assert r["contacts"]==["What color or material would you like for the cardigan?"]
            elif mode:
                assert len(r["contacts"])==1 and "color listed as brown, blue" in r["contacts"][0]
            else:assert r["contacts"]==([PAY] if len(replies)==1 else [ASK,PAY])
        assert now["contacts"]==prev["contacts"]
        success=now["charged"]==1100*allowed
        prior=prev["charged"]==1100*allowed
        if prior and not success:lost.append(key)
        if not prior and success:gained.append(key)
        if not success:remaining.append(key)
        if len(now["model"])>len(prev["model"]) or now["steps"]>prev["steps"]:more.append(key)
        if prior:assert prev==now
        counts.update(new[key]["hits"])
    assert not lost
    assert gained==["new refusal","preexisting cap","automatic cap","held choice","held ordinal"],gained
    assert more==gained
    assert remaining==["unsolicited refusal","unsolicited limit"]
    for k in ("late strict","late inclusive"):
        assert new[k]["hits"]["Interview.note_reply.<locals>.<genexpr> explicit"]==1
        assert new[k]["hits"]["condition"]==1
    assert new["preexisting cap"]["hits"]["Request.record_spending explicit"]==1
    assert new["new refusal"]["hits"]["hold"]==1
    assert new["held choice"]["hits"]["restore"]==new["held ordinal"]["hits"]["restore"]==1
    assert new["choice and grant"]["hits"]["restore"]==0
    return dict(control=S["PIN"],installed=S["FINAL"],cases=len(CASES),gains=gained,losses=lost,
                more=more,remaining=remaining,hits=counts,inputs=CASES,arms=results)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(),indent=1))
