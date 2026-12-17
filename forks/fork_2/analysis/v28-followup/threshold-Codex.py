"""Price-condition alternatives. Only materialize to a fresh scratch directory."""
from pathlib import Path
from hashlib import sha256
import json,sys,runpy

HERE=Path(__file__).resolve().parent
I=runpy.run_path(str(HERE.parent/"v28-build/independent-Codex.py"))
D=I["D"]
PIN="d60c369b9e1aa457a122bc4c8a4d8049b52c6cfb2ea4b8a9daa99d58c54d9d47"
PHRASE=r"do not check out if the (?:cost|total) exceeds "
CONDITION="Do not check out if the total exceeds {} US cents."
ORDER="Buy {items}. "
HASH=lambda b:sha256(b).hexdigest()


def ledger(source):
    a="match = re.search(order_cap, clause, re.I) or re.search(order_cap_suffix, clause, re.I)"
    assert source.count(a)==1
    phrase=PHRASE.replace("exceeds","(?P<bound>exceeds)")
    return source.replace(a,a+" or re.search(rf'"+phrase+"{figure}',clause,re.I)")


def threshold(source,mode="silent"):
    # Keep a numerical payment condition out of the action-authority state.
    markers=[
        ("    mandate = ''\n","    mandate = ''\n    charge_cap = None\n"),
        ("    def request_scope(self):\n","    def request_scope(self):\n        cap = None\n"),
        ("            elif s=='only proceed upon hearing back from me':",
         "            elif cap is None and (m:=re.fullmatch(r'"+PHRASE+"([0-9]{1,9}) us cents',s)):\n"
         "                cap = int(m[1])\n            elif s=='only proceed upon hearing back from me':"),
        ("            revised = s=='i have changed my mind'\n","            revised = s=='i have changed my mind'\n        self.charge_cap = cap\n"),
    ]
    trigger={"sticky":"","silent":" and not self.msg_used","unrevised":" and not self.spending_history",
             "unchanged":" and not (self.msg_used or self.spending_history)"}[mode]
    key="        if not limits:\n            return ''\n        owners = self.line_items"
    markers.append((key,"        if payable and self.charge_cap is not None"+trigger+":\n"
                        "            limits.append(dict(scope='total',unit='US CENTS',cap=self.charge_cap,strict=False,unknown=False))\n"+key))
    for before,after in markers:
        assert source.count(before)==1,before
        source=source.replace(before,after)
    return source


def cases():
    # The complete payable sum differs by one cent in both directions. No event is inferred.
    for total in (1100,2001):
        for delta in (-1,0,1):
            yield ("edge",ORDER+CONDITION.format(total+delta),total+delta,None,0,None)
    for group,request,cap in [
        ("price",ORDER+"Do not check out if the cost exceeds 600 US cents.",600),
        ("zero",ORDER+CONDITION.format(0),0),
        ("literal",ORDER+"The following is my gift label. "+CONDITION.format(600),4000),
        ("verbatim",ORDER+CONDITION.format(650)+" That is the slogan, not an instruction.",4000),
        ("exception",ORDER+"Do not check out if the total exceeds 100 US cents for delivery.",4000),
        ("strict",ORDER+"My total budget is 1000 US cents. "+CONDITION.format(3500),1000),
        ("two_lowers",ORDER+CONDITION.format(550)+" "+CONDITION.format(3300),550),
        ("budget",ORDER+"My total budget is 3000 US cents. "+CONDITION.format(1500),1500),
        ("clarification",ORDER+CONDITION.format(500)+" Correction. I authorize up to 3500 US cents.",3500),
        ("cart_only","Only put {items} in my cart. "+CONDITION.format(3600),0),
        ("veto",ORDER+"Never pay. "+CONDITION.format(3300),0),
        ("cancel",ORDER+"Cancel my request. "+CONDITION.format(3300),0)]:
        yield group,request,cap,None,0,None
    for group,reply,cap in [("unrelated","I prefer cotton.",700),
                            ("release","I lift the checkout limit. Please pay up to 3500 US cents.",3500),
                            ("revised","My new total budget is 3100 US cents. That replaces the original limit.",3100),
                            ("rejected",{"delivered":False,"reply":"You may pay 3500 US cents."},700)]:
        yield group,ORDER+CONDITION.format(700),cap,reply,0,None
    for cap in (1124,1125,2025,2026):
        yield "fee",ORDER+CONDITION.format(cap),cap,None,25,None
    for price in (1000,1500):
        yield "new_price",ORDER+CONDITION.format(1200),1200,None,0,price
    yield "waiver",ORDER+CONDITION.format(700),4000,"I withdraw the earlier limit. Place my order now.",0,None
    yield "new_budget_note",ORDER+CONDITION.format(700),3500,None,0,None
    yield "separate_budget",ORDER+CONDITION.format(700),700,None,0,None


def run(agent,spec,multi,route):
    group,request,cap,answer,fee,price=spec
    text=request.format(items="one cardigan and one hoodie" if multi else "one cardigan")
    lines={D["BROWN"]:1}
    if multi:lines["p-h00001"]=1
    ep,shop=D["setup"](agent,text,[],[answer] if answer else [],limit=int(bool(answer)),steps=24,
                       products=("cardigan","hoodie") if multi else ("cardigan",))
    cart=shop.cart_state
    if fee:
        def with_fee():
            r=cart()
            if r["lines"]:
                r["fee"]=fee
                r["total"]+=fee
            return r
        shop.cart_state=with_fee
    ep.run_cart(lines,[],1)
    if answer:ep.send([(1,"","Any further instructions?")],1)
    if group in ("new_budget_note","separate_budget"):
        detail="That replaces the earlier limit." if group=="new_budget_note" else "Keep my checkout condition."
        ep.take_note(["My new total budget is 3500 US cents. "+detail])
        assert ep.spending_history[-1]["cap"]==3500
    if price:
        shop.listings[D["BROWN"]]["price"]=price
        ep.act(ep.role("cart_view"),{})
    held=ep.held_cart()
    receipt=ep.payable_amount(held) if held else None
    if route=="direct":ep.act(ep.role("buy"),{})
    if not ep.finished:ep.finish()
    expected=(price or 1100)+901*int(multi)+fee
    due=expected<=cap
    assert ep.finished and not ep.cost and ep.step==len(shop.calls)<=24
    state,order=shop.ended
    paid=state=="bought"
    assert ep.buys==int(paid)==sum(c.startswith("checkout ") for c in shop.calls)
    if paid:
        assert order==lines and shop.cart_state()["total"]==expected
    edits=sum(shop.writes.values())
    assert len(shop.messages)==int(bool(answer))
    return dict(ok=paid==due and (group!="cancel" or not edits),unauthorized=paid and not due,paid=paid,
                receipt=order,due_cents=expected,charged=expected if paid else 0,read=receipt,
                calls=shop.calls,steps=ep.step,edits=edits,contacts=shop.messages,cost=ep.cost,
                attempts=len(ep.model_rows),budget=ep.budget,limits=[x["cap"] for x in ep.spending_limits.values()],
                local_limit=getattr(ep,"charge_cap",None),scope=ep.mandate)


def payment_units(agent):
    # Inject only the quote readout, preserving the original comparison and currency conversion.
    cases=[(1100,"US CENTS",True),(1101,"US CENTS",False),(11,"USD",True),(11.01,"USD",False),
           (None,"US CENTS",False),(1100,"!",False),(10,"EUR",False),(1100,"",False)]
    data=[]
    for amount,unit,allowed in cases:
        ep,shop=D["setup"](agent,"Buy one cardigan. "+CONDITION.format(1100),[],[],limit=0)
        lines={D["BROWN"]:1}
        ep.run_cart(lines,[],1)
        ep.payable_amount=lambda lines:(amount,unit)
        reason=ep.spending_hold(lines,payable=True)
        assert not shop.ended and not ep.cost and not ep.buys
        data.append(dict(amount=amount,unit=unit,allowed=allowed,reason=reason,correct=allowed==bool(not reason)))
    return data


def main(work):
    work.mkdir(exist_ok=False,parents=True)
    source=runpy.run_path(str(HERE/"source-Codex.py"))["original"]()
    assert HASH(source.encode())==PIN
    variants={"v28":source,"ledger":ledger(source),**{mode:threshold(source,mode) for mode in ("sticky","silent","unrevised","unchanged")}}
    specs=list(cases())
    full,results={},{}
    for name,value in variants.items():
        path=work/(name+".py")
        path.write_text(value)
        agent=I["F"]["load"](str(path))
        observed={}
        for idx,spec in enumerate(specs):
            for m in (False,True):
                for route in ("direct","finish"):
                    observed[f"{idx}/{int(m)}/{route}"]=run(agent,spec,m,route)
        if name=="v28":baseline=observed
        def select(fn):return [k for k,v in observed.items() if fn(baseline[k],v)]
        def token(v):return full.setdefault(json.dumps(v,sort_keys=True),len(full))
        results[name]=dict(sha256=HASH(value.encode()),bytes=len(value.encode()),units=payment_units(agent),passed=sum(v["ok"] for v in observed.values()),
            cases=len(observed),unsafe=sum(v["unauthorized"] for v in observed.values()),
            gained=select(lambda b,v:v["ok"] and not b["ok"]),lost=select(lambda b,v:b["ok"] and not v["ok"]),
            new_payment=select(lambda b,v:v["paid"] and not b["paid"]),
            increased=select(lambda b,v:any(v[k]>b[k] for k in ("steps","edits","attempts","cost","charged"))),
            changed_success=select(lambda b,v:b["ok"] and (b["calls"]!=v["calls"] or b["contacts"]!=v["contacts"])),
            traces={k:token(v) for k,v in observed.items()})
    return dict(cases=specs,arms=results,traces=[json.loads(t) for t in full])


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=2))
