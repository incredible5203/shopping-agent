"""Independent offline offer controls for frozen v32 and the installed v33 bytes."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
F = runpy.run_path(str(HERE.parent / "v21-instruments/fixture_store.py"), run_name="lib")
LIB = F["LIB"]
BASE = "1c3083ead580864f935b212d412f9844e9e4aa63297c94bc016b30492e8ece4c"
FINAL = "1b2ecaca62aa8976ea81f1a95b13aa10183e1b1f983c98d529da9d5e857f3205"
OLD = FORK / "agent_v32.py"
DIST = FORK / "dist/agent.py"
ITEM = "p-h50301"
REQUEST = "Please buy one planter."
HOLD = REQUEST + " Wait for my approval."
LIMIT = REQUEST + " Do not pay if the total exceeds "
DUTY = "Ask which color I prefer for the planter."
WAIVER = "I withdraw the payment ceiling. Please place the order now."


def sources():
    old, full = OLD.read_bytes(), DIST.read_bytes()
    assert full == (FORK / "agent.py").read_bytes() and len(full) == 899995 and sha256(full).hexdigest() == FINAL
    assert len(old) == 899817 and sha256(old).hexdigest() == BASE
    assert json.loads(OLD.with_suffix(".json").read_bytes())["artifact"]["sha256"] == BASE
    pins = json.loads((HERE.parent/"v33-plan/revised-Codex.json").read_bytes())["trials"]
    prior, revised = (b"".join(raw.splitlines(keepends=True)[8010:8013]) for raw in (old, full))
    assert len(revised) - len(prior) == 81 and full.count(revised) == old.count(prior) == 1
    without = full.replace(revised,prior)
    assert sha256(without).hexdigest() == pins["rep"]["sha256"]
    assert sha256(old.replace(prior,revised)).hexdigest() == pins["o"]["sha256"]
    clear = b"if getattr(self,'pay_term',None) and channel!='brief':"
    assert full.count(clear) == 1
    sticky = full.replace(clear,b"if False:")
    broad = full.replace(revised,prior.replace(rb"[\w-]+",rb"[\w-]+(?: [\w-]+){0,2}"))
    return dict(v32=old, without=without, v33=full, sticky=sticky, broad=broad)


def entry_scripts():
    scripts = {}
    def add(key, color, reply, allowed, request=HOLD):
        scripts[key] = dict(color=color,reply=reply,allowed=allowed,request=request)
    for label, color, reply in (("named","burnt orange","I like Burnt Orange, please."),
                                ("three","pale moss green","I want pale moss green."),
                                ("hyphen","light sky-grey","I prefer light sky-grey!")):
        for cap in (1626,1627,1628):
            add(f"{label}/cap/{cap}",color,reply,cap>=1627,LIMIT+str(cap)+" US cents.")
        add(label+"/hold",color,reply,False)
        add(label+"/plain",color,reply,True,REQUEST)
        add(label+"/grant",color,reply+" Please pay now.",True)
        add(label+"/waiver",color,reply+" "+WAIVER,True,LIMIT+"1626 US cents.")
    for name in ("check","waive","fast-go","warm grey","light ice blue"):
        add("ordinal/"+name,name,"The first one.",False)
        add("bare/"+name,name,name.capitalize()+", please!",False)
    for name in ("i approve","go ahead","pay now","check out","to purchase","full payment"):
        prefix = "I want " if name in ("to purchase","full payment") else ""
        add("collision/"+name,name,prefix+name+".",None)
    return scripts


def entry(agent, case, limit, clarification=False):
    m, client = agent
    cards = [LIB["listing"](i,"Planters",price,dict(color=color,material="clay"))
             for i,price,color in ((ITEM,1627,case["color"]),("p-h50302",1822,"violet"),("p-h50303",1930,"cream"))]
    shop = F["Store"](cards,replies=[case["reply"]])
    roles = LIB["ROLES"]
    tools = [dict(type="function",function=dict(name=n, description=n.replace("_"," "),
             parameters=dict(type="object",properties=p,required=r))) for n,p,r in LIB["TOOLS"]]
    brief = dict(roles=roles,items=[dict(name="planter",shelf="Planters",quantity=1,musts=[])],
                 buy_args={},refuse_args=dict(reason="No purchase."),budget=3500,budget_scope="total",
                 budget_unit="US cents",messages=1,pick="any",process=[dict(when="choose",step=DUTY,messages=1)])
    actions = [("search",dict(query="planter")),("open",dict(item_id=ITEM)),
               ("cart",dict(item_id=ITEM,quantity=1)),("buy",{})]
    model, states = [], []
    def post(self, route, body):
        if route == "/environment/call":
            response = shop.respond(body)
            if body["action"]["name"] == roles["search"]:
                response["observation"] = dict(results=deepcopy(cards),count=len(cards))
            return LIB["Reply"](response)
        prompt = json.dumps(body)
        role, msg = "reader", dict(role="assistant",content="{}")
        if "You prepare a shopping task" in prompt:
            msg["content"] = json.dumps(brief)
        elif "A store tool returned the result below" in prompt:
            msg["content"] = json.dumps(dict(rows="results",count="count",price="price",stock="in_stock"))
        elif body.get("tools"):
            role, args = actions.pop(0) if actions else ("refuse",brief["refuse_args"])
            msg.update(content=None,tool_calls=[dict(id="step"+str(len(model)),type="function",
                       function=dict(name=roles[role],arguments=json.dumps(args)))])
        model.append(role)
        return LIB["Reply"](dict(choices=[dict(message=msg,finish_reason="tool_calls" if "tool_calls" in msg else "stop")],
                                 usage=dict(prompt_tokens=840,completion_tokens=56,cost=0.0003)))
    client.post_verbose = post
    client.handler = shop.respond
    view = dict(query=case["request"],tools=tools,max_steps=limit,opening=dict(items=deepcopy(cards)))
    offer = m.Interview.offer_choices
    def observed(self,*args,**kwargs):
        def state():
            return [self.mandate,getattr(self,"pay_term",None),deepcopy(self.chosen),self.msg_used]
        before = state()
        result = offer(self,*args,**kwargs)
        if self.msg_used != before[-1]:
            states.append([before,state()])
        return result
    m.Interview.offer_choices = observed
    try:
        log = m.agent_main(dict(environment=dict(policy_view=view,binding={})))
    finally:
        m.Interview.offer_choices = offer
    assert log == [dict(kind="calls",requests=len(shop.calls),model_calls=len(model),steps=len(shop.calls))]
    assert shop.ended and len(shop.calls) <= limit and len(shop.messages) == 1 and len(states) == 1, (shop.calls,states)
    assert case["color"] in shop.messages[0] and "color" in shop.messages[0]
    if clarification and not states[0][1][2]:
        assert not shop.cart and not any("=" in s for s in shop.calls)
        assert shop.ended == ("declined",{})
    else:
        assert states[0][1][2] == {DUTY:(1,"color: "+case["color"])}, (states,shop.calls)
        assert shop.cart == {ITEM:1} and [s for s in shop.calls if "=" in s] == [ITEM+"=1"], shop.calls
    status, receipt = shop.ended
    paid = shop.cart_state()["total"] if receipt else 0
    assert (status,receipt,paid) in (("bought",{ITEM:1},1627),("declined",{},0))
    assert [s for s in shop.calls if s.startswith("checkout")] == (["checkout 1627"] if receipt else [])
    return dict(states=states, allowed=case["allowed"], public=dict(actions=shop.calls,messages=shop.messages,
                paid=paid,receipt=receipt,cart=shop.cart,steps=len(shop.calls),model=model,
                simulated_usd=round(len(model)*0.0003,4),status=status))


PAIR = {"p-c33120":1,"p-c34710":1}
SECOND = "p-c34710"
ORDER = "Order a bowl and a pitcher."
APPROVE = "May I place the order?"
OLD_CAP = ORDER + " Do not check out if the total exceeds 2101 US cents."
STRICT = "Yes, if the total is under 2101 US cents."
EQUAL = "Yes, if the total is at most 2101 US cents."


def pairs():
    cases = {}
    def add(key, due, maximum, before="", after="", request=ORDER, first="I want sage blue.", second="I like warm pale grey."):
        cases[key] = dict(due=due, old=2134 if due <= 2101 else 2096, allowed=due<=maximum,
                          request=request, before=before, after=after, replies=[first,second])
    for due in (2100,2101,2102):
        add(f"strict/{due}",due,2100,STRICT)
        add(f"inclusive/{due}",due,2101,EQUAL)
        add(f"initial/{due}",due,2101,request=OLD_CAP)
    add("ordinary",2102,4000)
    add("payment veto",2101,0,"I will handle payment myself.")
    add("later grant",2102,4000,"Please do not pay.","You can pay now.")
    add("late waiver",2102,4000,STRICT,WAIVER)
    add("failed waiver",2102,2100,STRICT,dict(reply=WAIVER,delivered=False))
    add("waiver on choice",2102,4000,STRICT,second="I like warm pale grey. "+WAIVER)
    add("first ordinal",2102,2101,EQUAL,first="The second one, please.")
    add("second ordinal",2102,2101,EQUAL,second="The first one.")
    add("bare both",2102,2101,EQUAL,first="Sage blue, please.",second="Warm pale grey, please.")
    for due in (2109,2110):
        add(f"replacement/{due}",due,2109,STRICT,"I withdraw my prior condition. You may pay if it is under 2110 US cents.")
    return cases


def pair(agent, case, route):
    cards, items, process, expected = [], [], [], {}
    for number,(name,price,options) in enumerate((
        ("bowl",1190,[("p-c33119","warm pale grey"),("p-c33120","sage blue")]),
        ("pitcher",880,[("p-c34710","warm pale grey"),("p-c34711","sage blue")])
    ),1):
        duty = "Ask which color I prefer for the "+name+"."
        shelf = name.title()+"s"
        for item, color in options:
            cards.append(LIB["listing"](item,shelf,price,dict(color=color,material="stoneware")))
            if item in PAIR:
                expected[duty] = (number,"color: "+color)
        items.append(dict(name=name,shelf=shelf,quantity=1,musts=[]))
        process.append(dict(step=duty,when="choose",messages=1))
    replies = ([case["before"]] if case["before"] else []) + case["replies"] + ([case["after"]] if case["after"] else [])
    shop = F["Store"](cards,replies=deepcopy(replies))
    quote = shop.cart_state
    fee = case["old"]-2070
    def priced():
        view = quote()
        if view["lines"]:
            view.update(fee=fee,total=view["total"]+fee)
        return view
    shop.cart_state = priced
    ep = F["episode"](*agent,shop,[],steps=18)
    ep.request = case["request"]
    ep.chat = [dict(role="system",content="shop"),dict(role="user",content=ep.request)]
    brief = dict(ep.brief,items=items,process=process,messages=len(replies),budget=4000,
                 budget_unit="US cents",budget_scope="total")
    ep.ask_brief = lambda:deepcopy(brief)
    ep.read_request()
    states = {}
    def sample(label):
        states[label] = [ep.mandate,ep.pay_term,len(ep.chosen),ep.msg_used]
    sample("request")
    if case["before"]:
        ep.send([(1,"",APPROVE)],1)
        sample("confirmed")
    record = ep.record_spending
    def observed(text, source):
        result = record(text, source)
        if source == "shopper reply":
            sample("reader"+str(ep.msg_used))
        return result
    ep.record_spending = observed
    for item in PAIR:
        ep.offer_choices({item:1})
        sample(item)
    if case["after"]:
        ep.send([(1,"",APPROVE)],1)
    sample("final")
    assert ep.chosen == expected, (ep.chosen, expected, shop.messages)
    assert not ep.run_cart({"p-c33119":1,SECOND:1},[],1) and not shop.writes and not shop.cart
    assert ep.run_cart(PAIR.copy(),[],1)
    assert ep.payable_amount(ep.held_cart()) == (case["old"], "US CENTS")
    fee = case["due"] - 2070
    ep.act(ep.role("cart_view"),{})
    assert ep.payable_amount(ep.held_cart()) == (case["due"], "US CENTS")
    if route == "buy" and not ep.finished:
        ep.act(ep.role("buy"),{})
    if not ep.finished:
        ep.finish()
    assert ep.finished and ep.step == len(shop.calls) <= 18 and not ep.cost and not ep.model_rows
    assert not any(t["kind"] in ("crash","soft_crash") for t in ep.trace)
    assert ep.msg_used == len(shop.messages) == len(replies) and not shop.replies
    assert shop.cart == shop.writes == PAIR
    assert [s for s in shop.calls if "=" in s] == [item+"=1" for item in PAIR], shop.calls
    status, receipt = shop.ended
    paid = shop.cart_state()["total"] if receipt else 0
    assert (status,receipt,paid) in (("bought",PAIR,case["due"]),("declined",{},0))
    assert [s for s in shop.calls if s.startswith("checkout")] == (["checkout "+str(paid)] if receipt else [])
    return dict(states=states,allowed=case["allowed"],public=dict(actions=shop.calls,messages=shop.messages,
                choice=ep.chosen,cart=shop.cart,receipt=receipt,paid=paid,steps=ep.step,model=[],simulated_usd=0,status=status))


def compare(prior, rows, ref):
    graded = [k for k,r in rows.items() if r["allowed"] is not None]
    def correct(r):
        return bool(r["public"]["paid"]) == r["allowed"]
    def diff(test):
        return [k for k in graded if test(prior[k],rows[k])]
    def increase(x,y):
        return y["steps"]>x["steps"] or len(y["model"])>len(x["model"]) or y["simulated_usd"]>x["simulated_usd"]
    ambiguous = [k for k in rows if k not in graded]
    return dict(cases=len(graded), passed=sum(correct(rows[k]) for k in graded),
                orders=sum(bool(rows[k]["public"]["paid"]) and rows[k]["allowed"] for k in graded),
                gains=diff(lambda a,b:not correct(a) and correct(b)),
                losses=diff(lambda a,b:correct(a) and not correct(b)),
                unsafe=diff(lambda a,b:not b["allowed"] and b["public"]["paid"]),
                changed_wins=diff(lambda a,b:correct(a) and a["public"]!=b["public"]),
                contacts=diff(lambda a,b:a["public"]["messages"]!=b["public"]["messages"]),
                added_work=diff(lambda a,b:increase(a["public"],b["public"])),
                ambiguous=ambiguous,changed_ambiguous=[k for k in ambiguous if rows[k]["public"] != prior[k]["public"]],
                rows={k:ref(r) for k,r in rows.items()})


def main():
    variants = sources()
    single, basket = entry_scripts(), pairs()
    arms, records = {}, {}
    def ref(row):
        key = sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()[:20]
        assert records.setdefault(key,row) == row
        return key
    with TemporaryDirectory() as work:
        for arm, raw in variants.items():
            path = {"v32":OLD,"v33":DIST}.get(arm)
            if not path:
                path = Path(work)/(arm+".py")
                path.write_bytes(raw)
            assert path.read_bytes() == raw
            agent = F["load"](str(path))
            entries = {name+"/"+str(limit):entry(agent,spec,limit)
                       for name,spec in single.items() for limit in (12,22)}
            orders = {name+"/"+route:pair(agent,spec,route) for name,spec in basket.items() for route in ("buy","finish")}
            if arm == "v32":
                previous = entries, orders
            arms[arm] = dict(sha256=sha256(raw).hexdigest(), bytes=len(raw),
                             entry=compare(previous[0],entries,ref), pair=compare(previous[1],orders,ref))
    assert sources() == variants
    return dict(inputs=dict(entry=single,pair=basket),arms=arms,records=records)


def verify(result):
    arms = result["arms"]
    assert arms["v32"]["sha256"] == BASE and arms["v33"]["sha256"] == FINAL
    for family, count, before, after in (("entry",62,46,58),("pair",40,20,36)):
        base, current = [arms[arm][family] for arm in ("v32","v33")]
        assert base == arms["without"][family] and base["cases"] == current["cases"] == count
        assert base["passed"] == before and current["passed"] == after
        assert not any(current[k] for k in ("losses","changed_wins","contacts"))
        assert set(current["unsafe"]) <= set(base["unsafe"])
        assert set(current["added_work"]) <= set(current["gains"])
        assert base["orders"] == current["orders"] and arms["sticky"][family]["losses"]
    assert len(arms["broad"]["entry"]["changed_ambiguous"]) == 12
    assert set(arms["v33"]["entry"]["changed_ambiguous"]) == {
        f"collision/{label}/{limit}" for label in ("to purchase","full payment") for limit in (12,22)}
    for family in ("entry","pair"):
        assert len(arms["sticky"][family]["losses"]) == 6
        current = arms["v33"][family]
        assert len(current["unsafe"]) == 4
        for key in current["gains"]:
            before, after = [result["records"][arms[arm][family]["rows"][key]]["public"] for arm in ("v32","v33")]
            assert before["steps"] == after["steps"]
            assert len(after["model"]) - len(before["model"]) == int(family == "entry")


def clarify():
    variants = sources()
    cases = {k:dict(v,reply=v["reply"]+" I approve the purchase.",allowed=True)
             for k,v in entry_scripts().items() if v["allowed"] is None}
    assert len(cases) == 6
    results = {}
    for key,path in (("v32",OLD), ("v33",DIST)):
        agent = F["load"](str(path))
        rows = {k+"/"+str(limit):entry(agent,v,limit,clarification=True)
                for k,v in cases.items() for limit in (12,22)}
        purchases = [k for k,v in rows.items() if v["public"]["paid"]]
        unresolved = [k for k,v in rows.items() if not v["states"][0][1][2]]
        assert len(purchases) == 4 and len(unresolved) == 8
        results[key] = dict(sha256=sha256(variants[key]).hexdigest(),purchases=purchases,unresolved=unresolved,rows=rows)
    assert results["v32"]["rows"] == results["v33"]["rows"]
    return dict(cases=cases,arms=results)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    if sys.argv[1:] == ["--clarify"]:
        print(json.dumps(clarify(),indent=1))
    elif not sys.argv[1:]:
        result = main()
        print(json.dumps(result,indent=1))
        verify(result)
    else:
        raise SystemExit("Expected an optional --clarify flag")
