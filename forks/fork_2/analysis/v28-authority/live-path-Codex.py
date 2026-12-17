"""Exercise agent_main with a local model and store, allowing the agent to choose its own question."""
from copy import deepcopy
from pathlib import Path
from hashlib import sha256
import json,sys,runpy

HERE=Path(__file__).resolve().parent
B=runpy.run_path(str(HERE.parent/"v28-build/dispatch-Codex.py"))
F,D,roles=B["F"],B["D"],B["ROLES"]
initial="Put one cardigan in my cart. Do not pay."
approval="Buy one cardigan. Get my approval before ordering."
waiting="Buy one cardigan. Only proceed upon hearing back from me."
plain="Buy one cardigan."


def examples():
    yield "active", initial,"Please do not pay now.",False
    yield "active_bare", initial,"Never check out.",False
    yield "active_preference",initial,"Brown is fine.",False
    yield "active_after",initial,"Only after tomorrow.",False
    yield "active_restart", initial,"I have changed my mind. Please place my order now.",True
    yield "active_price",initial,"Please pay if it is under 25 US cents.",False
    yield "active_delivery",initial,{"reply":"Please pay now.","delivered":False},False
    yield "approval",approval,"Don't buy now.",False
    yield "approval_valid",approval,"Please place the order.",True
    yield "approval_title",approval,"Please print 'Approved.'",False
    yield "hearing",waiting,"Brown is fine.",True
    yield "hearing_now",waiting,"Please do not check out now.",False
    yield "hearing_reject",waiting,"Do not pay.",False
    yield "plain",plain,"Wool is fine.",True
    yield "plain_direct",plain,"Please do not pay now.",False
    yield "plain_grant",plain,"Never pay by invoice. Use the standard checkout.",True


def episode(agent,request,answer):
    module,client=agent
    shop=F["Store"](F["LIB"]["CARDS"],replies=[deepcopy(answer)])
    model=[]
    brief=dict(roles=roles,items=[dict(name="cardigan",shelf="Cardigans",quantity=1,musts=[])],
               buy_args={},refuse_args={"reason":"Not proceeding."},process=[],pick="any",messages=1,
               budget=4000,budget_scope="total",budget_unit="US cents")
    def post(self,route,body):
        if route=="/environment/call":
            return F["LIB"]["Reply"](shop.respond(body))
        msg={"role":"assistant","content":"{}"}
        if "You prepare a shopping task" in json.dumps(body):
            msg["content"]=json.dumps(brief)
        elif body.get("tools"):
            if not shop.calls:
                role,args="open",{"item_id":D["BROWN"]}
            elif not shop.cart:
                role,args="cart",{"item_id":D["BROWN"],"quantity":1}
            elif any(x=="buy" for x in model):
                role,args="refuse",brief["refuse_args"]
            else:
                role,args="buy",{}
            msg.update(content=None,tool_calls=[dict(id="t"+str(len(model)),type="function",
                       function=dict(name=roles[role],arguments=json.dumps(args)))])
        model.append(role if "tool_calls" in msg else "reader")
        reason="tool_calls" if "tool_calls" in msg else "stop"
        return F["LIB"]["Reply"](dict(choices=[dict(message=msg,finish_reason=reason)],
                                  usage=dict(prompt_tokens=1200,completion_tokens=80,cost=0.0004)))
    client.post_verbose=post
    client.handler=shop.respond
    view=dict(query=request,tools=deepcopy(B["TOOLS"]),max_steps=24,opening={"items":F["LIB"]["CARDS"]})
    trace=module.agent_main({"environment":{"policy_view":view,"binding":{}}})
    assert trace==[dict(kind="calls",requests=len(shop.calls),model_calls=len(model),steps=len(shop.calls))]
    assert len(shop.messages)==1 and len(shop.calls)<=24 and shop.ended,(shop.messages,shop.calls,trace)
    state,receipt=shop.ended
    bought=state=="bought"
    assert state in ("bought","declined") and shop.calls.count("checkout 1100")==int(bought)
    assert not bought or receipt=={D["BROWN"]:1}
    return dict(paid=bought,steps=len(shop.calls),calls=shop.calls,questions=shop.messages,
                model_requests=len(model),model=model,receipt=receipt,simulated_usd=round(.0004*len(model),4))


def main(work):
    out={}
    for name in ("base","scr","n","f","nf","odank"):
        path=work/(name+".py")
        agent=F["load"](str(path))
        rows={}
        for key,query,answer,expected in examples():
            row=episode(agent,query,answer)
            rows[key]=dict(ok=row["paid"]==expected,**row)
        out[name]=dict(sha256=sha256(path.read_bytes()).hexdigest(),rows=rows)
    base=out["scr"]["rows"]
    for arm in out.values():
        rows=arm["rows"]
        arm["results"]=dict(correct=sum(r["ok"] for r in rows.values()),misses=[k for k,r in rows.items() if not r["ok"]],
            gained=[k for k,r in rows.items() if r["ok"] and not base[k]["ok"]],
            changed_success=[k for k,r in rows.items() if r!=base[k] and base[k]["ok"]],
            different_questions=[k for k,r in rows.items() if r["questions"]!=base[k]["questions"]],
            more_calls=[k for k,r in rows.items() if any(r[t]>base[k][t] for t in ("steps","model_requests"))])
    return dict(arms=out,examples=list(examples()),method="Full agent_main. Scripted model and single-product store. No injected question. Zero external spending.")


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=2))
