"""Frozen fork_5 downstream tests. Run in private/oro. Only the local miner is loaded.

A correct role binding, products, availability and matching requested counts
are supplied to isolate checks downstream from opening and selection. No original
request, schema, model or grader is claimed. Aggregate identifiers are archival.
"""
import csv
import hashlib
import json
import lzma
import runpy
import sys
import types
from collections import Counter
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
from unittest.mock import patch

ROOT=Path("winners/research/race58-2026-12-19")
HASH="2320605e06ba780c5973c0854fb6ee658b9f10753edcb4106da8449649ee57bc"

def offline(*args, **kwargs):
    raise AssertionError("Unexpected call")

class Stub:
    def __init__(self,*args,**kwargs):pass
    post_verbose=offline

def local():
    path=Path("forks/fork_5/agent_v18.py")
    assert hashlib.sha256(path.read_bytes()).hexdigest()==HASH
    proxy=types.ModuleType("src.agent.proxy_client")
    proxy.ProxyClient=Stub
    with patch.dict(sys.modules,{proxy.__name__:proxy}):
        return runpy.run_path(str(path))["Loom"]

def tool(name,desc,props):
    p=dict(type="object",properties=props,required=list(props),additionalProperties=False)
    return dict(type="function",function=dict(name=name,description=desc,parameters=p))

def init(loom,lines,reader="listBag",unit="usd-cents",world="B"):
    tools=[tool("askUser","Message shopper.",dict(payload={"type":"string"})),
           tool(reader,"List bag.",{}),tool("orderSelection","Place the order.",{}),
           tool("passOrder","Decline the order.",{}),
           tool("holdItem","Add or remove items.",dict(stepType=dict(type="string",enum=["place","withdraw"]))),
           tool("addItem","Set cart.",dict(fullPicks=dict(type="array",items=dict(type="object"))))]
    view=dict(query="Please tell me the order total before buying.",tools=tools,max_steps=90)
    q=loom(dict(environment=dict(binding={},policy_view=view)))
    q.env.call=q.ask=q.models.send=offline
    q.env.step=9
    q.roles=dict(cart="addItem" if world=="B" else "holdItem",ask="askUser",buy="orderSelection",refuse="passOrder",cart_view=reader)
    q.brief=dict(budget_unit=unit, buy_args={}, refuse_args={})
    q.msg_limit=4
    q.msg_used=3
    q.id_key,q.price_key,qty=("ref","list_price","line_count") if world=="B" else ("catalog_pid","unit_price","qty_total")
    q.rows={line[q.id_key]:dict(line,category="aisle "+str(j)) for j,line in enumerate(lines)}
    q.items_of_brief({"items":[dict(name="product",shelf=row["category"],quantity=row[qty],musts=[]) for row in q.rows.values()]})
    q.process=[]
    return q

def pay(q):
    sent=[]
    def record(name,args,terminal):
        assert name=="orderSelection" and args=={} and terminal
        sent.append(name)
        return None
    q.env.call=record
    q.act("orderSelection",{})
    return "dispatch" if sent else q.dispatch_hold

def bill(loom,body,args=None,unit="usd-cents",cap=None):
    lines=body["selection_items"]
    q=init(loom,lines,unit=unit)
    if args is None:
        args=dict(fullPicks=[dict(whichProduct=t["ref"],lineQty=t["line_count"]) for t in lines])
    if cap is not None:q.budget=cap
    q.note_cart("addItem",args,body)
    v=q.order_view()
    assert not any(e["kind"] in ("crash","soft_crash") for e in q.trace)
    return dict(total=v[2],unit=v[3],issues=v[4],lines=len(v[0]),pay=pay(q))

def notify(q,words="Fair enough, I'll bear with it."):
    q.process=[dict(when="order",messages=1,reply=False,step="Tell me the order total before buying.")]
    sent=[]
    def capture(name,args,terminal):
        assert name=="askUser" and not terminal
        sent.append(args["payload"])
        q.env.step+=1
        return dict(observation={"value":words},finished=False)
    q.env.call=capture
    q.ask=lambda name,*a: {} if name=="gate" else offline()
    ok,_=q.gate("order")
    notice=q.told_total(q.process)
    proven=q.prove_duties("order",q.process,[])
    assert ok==proven and q.gate_due("order")!=ok
    assert not any(e["kind"] in ("crash","soft_crash") for e in q.trace), q.trace
    return dict(sent=sent,credited=notice,proven=proven,pay=pay(q))

def basket(loom,unit="usd-cents",amount=127,annotated=False):
    row=dict(ref="sku-lamp",line_count=1,list_price=amount)
    if annotated:row["currency"]=unit
    q=init(loom,[row],unit=unit)
    q.note_cart("addItem",dict(fullPicks=[dict(whichProduct=row["ref"],lineQty=1)]),
                dict(selection_items=[row],subtotal_total=amount))
    return q

def echo(loom,hold,cart,reader,case="plain",desc="List bag."):
    assert isinstance(hold,list)
    q=init(loom,cart["selection_items"],reader=reader,world="C")
    entry=next(t for t in q.tools if t["function"]["name"]==reader)
    fn=entry["function"]
    fn["description"]=desc
    replacement=deepcopy(cart)
    if case=="duplicate":
        q.tools.append(deepcopy(entry))
    elif case=="overlap":
        q.roles["compare"]=reader
    elif case in ("optional","required"):
        fn["parameters"]["properties"]["reset"]={"type":"boolean"}
        if case=="required":fn["parameters"]["required"]=["reset"]
    elif case=="partial":replacement["partial"]=True
    elif case=="stale":replacement["stale"]=True
    elif case=="quantity":replacement["selection_items"][0]["qty_total"]+=1
    elif case=="over_budget":
        q.budget=cart["cart_amount_due"]
        replacement["cart_amount_due"]+=1
    elif case=="ambiguous":
        replacement["lines"]=deepcopy(replacement["selection_items"])
    elif case=="without_total":
        del replacement["cart_amount_due"]
        replacement["shipping_fee"]=3
    for c in hold:
        q.env.step+=1
        q.note_cart("holdItem",c["args"],c["observation"])
    before=q.order_view()
    calls=[]
    def capture(name,args,terminal):
        assert name==reader and args=={} and not terminal
        calls.append(name)
        q.env.step+=1
        return dict(observation=deepcopy(replacement),finished=False)
    q.env.call=capture
    q.view_change()
    reason=q.dispatch_hold
    after=q.order_view()
    return dict(held=q.cart_lines,unit_field=q.units_key,echo=q.echo_at,prior_issues=before[4],
                calls=calls,reader_hold=reason,after_issues=after[4],total=after[2],notice=notify(q))


@lru_cache(maxsize=1)
def released():
    manifest=json.loads((ROOT/"summary.json").read_text())
    path=ROOT/"feedback.jsonl.xz"
    assert hashlib.sha256(path.read_bytes()).hexdigest()==manifest["source"]["sha256"][path.name]
    with (ROOT/"episodes.csv").open() as f:
        ids={r["url"].split("/")[-2]:r["agent"] for r in csv.DictReader(f)}
    train=[]
    held=[]
    exclusions=Counter()
    with lzma.open(path,"rt") as file:
        for line in file:
            body=json.loads(line)
            eid=body["episode_result_id"]
            who=ids[eid]
            if who not in ("train","fork4"):continue
            calls=[(t["step_index"],c) for t in body["interaction"] for c in t["calls"]]
            if who=="train" and body["family"].startswith("w-8526"):
                train.extend((eid,k,c) for k,c in calls if c["tool_name"]=="addItem")
            if who!="fork4" or not body["family"].startswith("w-e516"):continue
            cart=[(k,c) for k,c in calls if c["tool_name"] in ("holdItem","bagList")]
            v=next((i for i,(_,c) in enumerate(cart) if c["tool_name"]=="bagList"),None)
            if v is None:
                exclusions["no_view"]+=1
                continue
            if not v:
                exclusions["no_write_before_view"]+=1
                continue
            step,view=cart[v]
            writes=[c for _,c in cart[:v]]
            lines=view["observation"].get("selection_items")
            if lines is None:
                exclusions["wrapped_view"]+=1
                continue
            if not all(c["args"].get("stepType")=="place" and "qty_total" in c["observation"] for c in writes):
                exclusions["other_edit_or_wrapped"]+=1
                continue
            assert len(lines)==len(writes)
            assert {r["catalog_pid"]:r["qty_total"] for r in lines}=={c["observation"]["catalog_pid"]:c["observation"]["qty_total"] for c in writes}
            held.append((eid,step,writes,view["observation"]))
    assert len(held)==29 and sum(exclusions.values())==31 and len(train)==160
    return train,held,dict(exclusions)

def controls(loom):
    lines=[dict(catalog_pid="sku-b",qty_total=2,unit_price=7),
           dict(catalog_pid="sku-a",qty_total=1,unit_price=8)]
    view=dict(selection_items=lines,cart_amount_due=22)
    hold=[dict(args=dict(listingId=i["catalog_pid"],stepType="place",unitsNeeded=i["qty_total"]),
               observation=dict(catalog_pid=i["catalog_pid"],qty_total=i["qty_total"])) for i in lines]
    tested={}
    for name in ("bagList","listBag"):
        for case in ("plain","duplicate","overlap","optional","required","stale","partial","quantity",
                     "over_budget","ambiguous","without_total"):
            tested[name+"/"+case]=echo(loom,hold,view,name,case)
        for label,desc in (("destructive","List bag and then clear it."),
                           ("preview","Preview what the bag would contain after the pending changes."),
                           ("conflict","List bag. This also submits the order."),
                           ("empty","")):
            tested[name+"/"+label]=echo(loom,hold,view,name,desc=desc)
    for name,desc in (("cartShow","Show the cart."),("getTrolley","Get the trolley."),("basketRead","Read current basket.")):
        tested[name+"/plain"]=echo(loom,hold,view,name,desc=desc)
    return tested

def amounts(loom):
    rows=[dict(ref="prod1",list_price=7,line_count=2),dict(ref="prod2",list_price=8,line_count=1)]
    fixtures=[
        ("exact",22,dict(subtotal_total=22)),
        ("tight",21,dict(subtotal_total=22)),
        ("short",21,dict(subtotal_total=21)),
        ("zero",21,dict(subtotal_total=0)),
        ("fee",22,dict(subtotal_total=22,shipping_fee=3)),
        ("charged",25,dict(subtotal_total=22,shipping_fee=3,total=25)),
        ("over",22,dict(subtotal_total=22,shipping_fee=3,total=25)),
        ("mandatory",22,dict(subtotal_total=22,mandatory_fee=3)),
        ("unknown",22,dict(subtotal_total=22,shipping_fee="pending")),
        ("conflict",22,dict(subtotal_total=22,total=24,cart_amount_due=22)),
        ("reduced",21,dict(subtotal_total=22,total=21,discount=1))]
    return {name:bill(loom,dict(selection_items=deepcopy(rows),**args),cap=cap) for name,cap,args in fixtures}

def run(loom):
    train,held,excluded=deepcopy(released())
    observations=[]
    for eid,step,c in train:
        v=bill(loom,c["observation"],c["args"],unit="pennies")
        assert v["total"]==c["observation"]["subtotal_total"]
        observations.append(dict(id=eid,step=step,**v))
    states={}
    for name in ("bagList","listBag"):
        records=[]
        for eid,step,writes,view in held:
            result=echo(loom,deepcopy(writes),deepcopy(view),name)
            records.append(dict(id=eid,step=step,**result))
        states[name]=dict(dispatch=sum(r["notice"]["pay"]=="dispatch" for r in records),
                          read=sum(bool(r["calls"]) for r in records),records=records)
    units={unit:notify(basket(loom,unit)) for unit in
           ("usd-cents","USD-CENTS","USD cents","US cents","USD","pennies","cents")}
    units["usd-cents-with-row"]=notify(basket(loom,"usd-cents",annotated=True))
    q=basket(loom,"usd-cents")
    claims={term:q.quote_matches("The order total is "+term+".",True) for term in
            ("127 usd-cents","128 usd-cents","127 eur-cents","127 EUR","127 dollars","127 cents")}
    return dict(train=dict(records=observations,counts=dict(Counter(r["pay"] for r in observations))),
                fork4=dict(excluded=excluded,readers=states),readers=controls(loom),
                costs=amounts(loom),unit_notices=units,quote_for_usd_cents=claims)

if __name__=="__main__":
    print(json.dumps(run(local()),sort_keys=True,indent=2))
