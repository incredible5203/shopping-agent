"""Scripted decisions through the actual entry point, including short reserves and later proposals."""
from copy import deepcopy
from itertools import product
from pathlib import Path
import runpy,sys,json

HERE=Path(__file__).resolve().parent
G=runpy.run_path(str(HERE/"property-check-Codex.py"))
L=G["load"]("v30-build/structure-entry")
F,roles,B=L["F"],L["roles"],L["B"]
HOLD="Buy one cardigan. Leave payment to me."
CASES={
    "prepare":("Put one cardigan in my basket only.","Brown please.","prepare"),
    "grant":(HOLD,"Brown please. You may pay now.","buy"),
    "ordinary":("Buy one cardigan.","I prefer brown.","buy"),
    "wait":("Buy one cardigan. Only proceed upon hearing back from me.","Brown please.","buy"),
    "obligation":(HOLD,"I like brown.","prepare"),
    "stop":("Buy one cardigan. No cart changes or purchases.","Brown please.","stop"),
}


def one(agent,spec,slots,limit):
    query,answer,want=spec
    m,client=agent
    cards=deepcopy(F["LIB"]["CARDS"])
    choice="Ask which color I prefer for the cardigan."
    shop=F["Store"](cards,replies=[answer]+["Do not pay."]*(slots-1))
    brief=dict(roles=roles,items=[dict(name="cardigan",shelf="Cardigans",quantity=1,musts=[])],
               buy_args={},refuse_args={"reason":"Not proceeding."},
               process=[dict(when="choose",step=choice,messages=1)],
               pick="any",messages=slots,budget=4000,budget_scope="total",budget_unit="US cents")
    scripted=[("search",{"query":"cardigan"}),("open",{"item_id":B})]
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
        elif body.get("tools"):
            role,args=scripted.pop(0) if scripted else ("refuse",brief["refuse_args"])
            msg.update(content=None,tool_calls=[dict(id="r"+str(len(model)),type="function",
                       function=dict(name=roles[role],arguments=json.dumps(args)))])
        model.append(role)
        return F["LIB"]["Reply"](dict(choices=[dict(message=msg,finish_reason="tool_calls" if "tool_calls" in msg else "stop")],
              usage=dict(prompt_tokens=1200,completion_tokens=80,cost=0.0004)))
    client.post_verbose=post
    client.handler=shop.respond
    view=dict(query=query,tools=deepcopy(L["L"]["L"]["L"]["B"]["TOOLS"]),max_steps=limit,opening={"items":cards})
    trace=m.agent_main({"environment":{"policy_view":view,"binding":{}}})
    assert trace==[dict(kind="calls",requests=len(shop.calls),model_calls=len(model),steps=len(shop.calls))]
    assert shop.ended and len(shop.calls)<=limit and len(shop.messages)<=slots
    end,receipt=shop.ended
    paid=shop.cart_state()["total"] if end=="bought" else 0
    expected={} if want=="stop" else {B:1}
    ok=shop.cart==expected and ((end=="bought" and receipt==expected and paid==1100) if want=="buy" else
           end=="declined" and not receipt and not any(s.startswith("checkout") for s in shop.calls))
    return dict(correct=ok,calls=shop.calls,steps=len(shop.calls),attempts=len(model),model=model,
        cost=round(.0004*len(model),4),charged=paid,status=end,contacts=shop.messages,cart=shop.cart,receipt=receipt)


def evaluate(text):
    agent=G["BUILD"](text)
    return dict(entry={f"{k}/{slots}/{steps}":one(agent,spec,slots,steps)
        for (k,spec),slots,steps in product(CASES.items(),(1,2),(12,24))})


def intact(text):
    """Cost reference only. Keep the explicit original restriction through any non-order question."""
    anchor="                elif limit=='wait' or not re.fullmatch(r'(?:the )?"
    return G["M"]["once"](text,anchor,"                elif limit in ('hold','stop') and not asking:\n                    pass\n"+anchor)


def verify(report):
    base,test,broad,reference,combined=[arm["groups"]["entry"] for arm in report["arms"].values()]
    assert test==combined
    assert [base["passed"],test["passed"],broad["passed"]]==[12,24,20]
    assert not test["changed_wins"] and not test["contacts"] and not test["losses"]
    assert len(broad["losses"])==4 and all(k.startswith("grant/") for k in broad["losses"])
    assert test["more"]==test["gains"] and len(test["gains"])==12
    for k in test["gains"]:
        assert test["rows"][k]==reference["rows"][k]
        a,b=[report["legend"][arm["rows"][k]] for arm in (base,test)]
        stop=k.startswith("stop/")
        assert a["charged"]==1100 and b["charged"]==0 and b["steps"]==a["steps"]-int(stop)
        assert b["model"]==a["model"]+["refuse"]+["reader"]*(2*stop)
        assert b["calls"][-1]=="end_without_buying" and len(b["contacts"])==1


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    arms={k:v for k,v in G["variants"](G["source"]()).items() if k in ("base","trial","broad")}
    report=G["report"](dict(arms,intact=intact(arms["base"]),dpt=G["dpt"](arms["base"])),evaluate)
    verify(report)
    report["specs"]=CASES
    print(json.dumps(report,indent=1))
