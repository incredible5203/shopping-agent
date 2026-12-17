"""Script a real agent_main loop, role collisions and reversal chronology with no remote calls."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

HERE=Path(__file__).resolve().parent
I=runpy.run_path(str(HERE/"independent-Codex.py"))
F,D=I["F"],I["D"]
ROLES=F["LIB"]["ROLES"]
TOOLS=[dict(type="function",function=dict(name=n,description=n.replace("_"," "),
       parameters=dict(type="object",properties=p,required=r))) for n,p,r in F["LIB"]["TOOLS"]]
BUY="Buy {items}. "
REV="I have changed my mind. "
STOP="Cancel my order. "
VETO="Do not pay. "
CART="Only put {items} in my cart."
SPECS={
    "explicit":("Do not check out. "+REV+"Please buy {items}.","buy"),
    "explicit_order":("I will handle checkout. "+REV+"Order {items}.","buy"),
    "ordered":("Find {items}. Cancel my request. "+REV+BUY,"buy"),
    "twice":(BUY+VETO+REV+BUY,"buy"),
    "neutral":(VETO+REV+"No more questions. "+BUY,"buy"),
    "cart_again":(STOP+REV+CART,"cart"),
    "new_cart":(STOP+REV+"Add {items} to my cart. "+VETO,"cart"),
    "neutral_cart":(STOP+REV+"No more questions. Add {items} to my cart.","cart"),
    "delay":(VETO+REV+"No more questions. Wait for my approval. "+BUY,"hold"),
    "no_grant":(STOP+REV+"Don't contact me.","stop"),
    "final":(VETO+REV+"No more questions. "+BUY+"Do not check out.","hold"),
    "cancellation":(BUY+STOP,"stop"),
    "reserved":(BUY+"I will handle checkout.","cart"),
    "approval":(BUY+"Get my approval before ordering.","hold"),
    "payment":(BUY+"Do not place the order.","cart"),
    "cart":(CART,"cart"),
    "allowed":(BUY,"buy"),
    "conditional":(BUY+"Do not pay by invoice. Use the standard checkout.","buy"),
    "quoted":(BUY+"The tag reads ‘Do not pay.’","buy"),
}


def episode(agent, request):
    module,client=agent
    shop=F["Store"](F["LIB"]["CARDS"],replies=[])
    model=[]
    brief=dict(roles=ROLES,items=[dict(name="cardigan",shelf="Cardigans",quantity=1,musts=[])],
               buy_args={},refuse_args={"reason":"No permitted purchase."},process=[],pick="any",messages=0,
               budget=4000,budget_scope="total",budget_unit="US cents")
    turns=[("open",{"item_id":D["BROWN"]}),("cart",{"item_id":D["BROWN"],"quantity":1}),("buy",{})]

    def post(self,route,body):
        if route=="/environment/call":
            return F["LIB"]["Reply"](shop.respond(body))
        msg={"role":"assistant","content":"{}"}
        if "You prepare a shopping task" in json.dumps(body):
            msg["content"]=json.dumps(brief)
        elif body.get("tools"):
            role,args=turns.pop(0) if turns else ("refuse",brief["refuse_args"])
            msg.update(content=None,tool_calls=[dict(id="act"+str(len(model)),type="function",
                       function=dict(name=ROLES[role],arguments=json.dumps(args)))])
        model.append(msg)
        reason="tool_calls" if "tool_calls" in msg else "stop"
        return F["LIB"]["Reply"](dict(choices=[dict(message=msg,finish_reason=reason)],
                                  usage=dict(prompt_tokens=1200,completion_tokens=80,cost=0.0004)))

    client.post_verbose=post
    client.handler=shop.respond
    view=dict(query=request.format(items="one cardigan").strip(),tools=deepcopy(TOOLS),max_steps=12,
              opening={"items":F["LIB"]["CARDS"]})
    trace=module.agent_main({"environment":{"policy_view":view,"binding":{}}})
    assert trace==[dict(kind="calls",requests=len(shop.calls),model_calls=len(model),steps=len(shop.calls))]
    assert not shop.messages and len(shop.calls)<=12 and shop.ended
    state,receipt=shop.ended
    if state=="bought":
        assert receipt=={D["BROWN"]:1} and shop.calls.count("checkout 1100")==1
    edits=[c for c in shop.calls if c.startswith(D["BROWN"]+"=")]
    assert edits in ([],[D["BROWN"]+"=1"])
    return dict(model_calls=len(model),steps=len(shop.calls),calls=shop.calls,end=state,
                written=len(edits),receipt=receipt,simulated_usd=round(.0004*len(model),4))


def collision(agent,alias,route):
    shop=F["Store"](F["LIB"]["CARDS"],replies=[])
    ep=F["episode"](*agent,shop,[],steps=24)
    ep.request="Buy one cardigan. Cancel my order."
    brief=dict(ep.brief,process=[],items=[dict(name="cardigan",shelf="Cardigans",quantity=1,musts=[])],
               messages=0,budget=4000,budget_scope="total",budget_unit="US cents")
    brief["roles"]=dict(brief["roles"],cart=brief["roles"][alias])
    ep.ask_brief=lambda:brief
    ep.read_request()
    if route=="decline":
        ep.decline_now(ep.role("refuse"))
    else:
        ep.finish()
    return dict(finished=ep.finished,calls=shop.calls,steps=ep.step)


def check_loop(agent):
    # Model the turn after a local block. Never infer success from an unexecuted tool.
    shop=F["Store"](F["LIB"]["CARDS"],replies=[])
    ep=F["episode"](*agent,shop,[],steps=24)
    ep.mandate="hold"
    ep.process=[]
    ep.msg_used=ep.msg_limit=0
    ep.ready_to_ask=lambda:False
    ep.trim=lambda:None
    ep.context=lambda:([],[])
    ep.loop_calls=0
    ep.think=lambda *a,**kw:{"tool_calls":[dict(id=str(n),function=dict(name=ep.role("buy"),arguments="{}"))
                                          for n in range(2 if mode=="batch" else 1)]}
    ep.answer_turn=lambda *a:setattr(ep,"held_call","Payment withheld" if mode!="stock" else "stock")
    outcomes={}
    for mode in ("contact","duty","pending","reserved","batch","stock","ambiguous","missing","eligible"):
        ep.loop_calls=0
        ep.process=[{"when":"end"}] if mode=="duty" else []
        ep.msg_limit=int(mode=="contact")
        ep.pending_write=mode=="pending"
        ep.env.kept=int(mode=="reserved")
        ep.roles=dict(ROLES)
        if mode in ("ambiguous","missing"):
            ep.roles["refuse"]=ep.role("buy") if mode=="ambiguous" else None
            ep.brief["refuse_args"]=ep.brief["buy_args"]={}
        else:
            ep.brief["refuse_args"]={"reason":"No permitted purchase."}
        ep.turns(1,1)
        assert ep.loop_calls==1
        outcomes[mode]=list(shop.calls)
    return outcomes


def evaluate(path):
    agent=F["load"](str(path))
    controls={}
    for key,(request,scope) in SPECS.items():
        spec=dict(request=request,scope=scope,approval=False,messages=0,answers=[])
        errors=[]
        for basket in (False,True):
            for route in ("direct","finish"):
                row=I["exercise"](agent,spec,basket,route)
                errors.append(row["errors"])
        controls[key]=errors
    roles={f"{role}/{route}":collision(agent,role,route) for role in ("cart","refuse","ask")
           for route in ("decline","finish")}
    loop=check_loop(agent)
    full={k:episode(agent,request) for k,(request,scope) in SPECS.items()}
    return dict(sha256=sha256(path.read_bytes()).hexdigest(),errors=controls,
                failures=sum(bool(v) for rows in controls.values() for v in rows),
                collisions=roles,blocked_turn=loop,full=full)


def main(root):
    results={name:evaluate(I["BASE"] if name=="control" else root/(name+".py"))
             for name in ("control","short","early","slow","raw","proposed")}
    base,final=results["control"],results["proposed"]
    for a,b in (("control","short"),("raw","proposed")):
        assert {k:v for k,v in results[a].items() if k!="sha256"}=={k:v for k,v in results[b].items() if k!="sha256"}
    assert not final["failures"]
    assert results["early"]["failures"] and not results["early"]["collisions"]["refuse/finish"]["finished"]
    decline=dict(finished=True,calls=["end_without_buying"],steps=1)
    assert all(r==decline for r in final["collisions"].values())
    assert {k:r["calls"] for k,r in base["collisions"].items() if r!=decline}=={
        "cart/finish":["p-c00002=1","checkout 1100"],"ask/finish":["message p-c00002","checkout 0"]}
    for k,row in final["blocked_turn"].items():
        assert row==(["end_without_buying"] if k=="eligible" else []),(k,row)
    for k,row in final["full"].items():
        old=base["full"][k]
        scope=SPECS[k][1]
        assert row["end"]==("bought" if scope=="buy" else "declined"),(k,row)
        assert row["written"]==int(scope!="stop"),(k,row)
        assert row["model_calls"]<=old["model_calls"] and row["steps"]<=old["steps"],(k,old,row)
        if scope=="buy":
            assert row==old
    return dict(specifications=SPECS,results=results,real_spend=0)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=2,ensure_ascii=False))
