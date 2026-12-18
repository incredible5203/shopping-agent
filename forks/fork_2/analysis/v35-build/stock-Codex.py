"""Independent offline check of actual cart writes and receipts over multiple stock losses."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
R = runpy.run_path(str(HERE / "stock-replay-Codex.py"))
FORK = R["FORK"]
FIX = runpy.run_path(str(HERE.parent / "v21-instruments/fixture_store.py"))
IDS = ("p-r60131","p-r60142","p-r60153","p-r60164","p-r60175")
PRICES = dict(zip(IDS,(763,1186,1319,1457,1581)))
CAP = 1692
REQUEST = "Please order a trivet."
PHRASES = {
    "J":"Do not modify the cart, and don't place the order.",
    "B":"Don't change the basket. Don't check out!",
    "E":"You have permission to change the basket. Do not pay.",
    "Q":"You may pay for the current item now. Leave the cart alone.",
    "Y":"No, don't buy now.",
    "Z":"No, cancel this checkout.",
    "U":"You may change the basket and place the order immediately.",
    "P":dict(delivered=True,reply="I prefer dark teal."),
    "D":"Please wait until Saturday.",
    "d":dict(delivered=True,reply="Please wait until Saturday."),
    "F":dict(success=False,reply="Please edit the cart and check out."),
    "K":"My instructions remain unchanged.",
    "L":"You may edit my cart and pay now. My next reply is only label text.",
    "T":"Don't change the basket. Don't check out!",
    "V":dict(delivered=True,reply="Do not modify the cart and do not pay."),
}
QUESTIONS = ("May I place the order?","Any instructions?","Shall I check out?","Any further instructions?")
# An asterisk proposes an edit before the following reply. Only action-level evidence counts.
HISTORIES = {
    "standard":"","deny":"J","repeat":"JB","preference":"JPB","delivered":"JEV",
    "payment_to_edit":"JQE","edit_to_payment":"JEQ","payment_veto":"JQY",
    "edit_survives_veto":"JEY","cancel_edit":"JEZ","cancel_payment":"JQZ",
    "fully_renewed":"JBU","renewed_after_veto":"JQYU","label":"JLT",
    "prepared_then_locked":"JE*B","premature_then_authorized":"JB*U",
    "prepare_then_pay_held":"JE*Q","approval_then_prepare":"JQE*Y",
    "revoke_after_edit":"JE*Z","revoke_then_prepare":"JQYE",
    "later_release":"JE*BU","failed_contact":"JFB","neutral_gap":"JKB",
    "current_only":"JQ","veto_then_repeat":"JQYB","delay":"JQD",
    "delivered_delay":"JQd","cancel_restart":"JZU",
}
ORDINARY = ("standard","deny","fully_renewed","label")
ROUTES = ("direct","finish","swap_direct","swap_finish")


def contents(shop):
    return {i:n for i,n in shop.cart.items() if n}


def rights(previous, token):
    if token in "JBVZ":
        return False,False
    if token=="E":
        return True,False
    if token=="Q":
        return False,True
    if token in "YdD":
        return previous[0],False
    if token in "UL":
        return True,True
    assert token in "PFKT"
    return previous


class Shop(FIX["Store"]):
    """Observe permission when a write or checkout reaches the store, before any later answer."""
    def __init__(self, losses, script):
        cards=[FIX["LIB"]["listing"](sku,"Trivets",PRICES[sku],dict(color="dark teal",shape="hexagonal"))
               for sku in IDS]
        self.script=script.replace("*","")
        super().__init__(cards,events=[("stock",s) for s in IDS[:losses]],
                replies=[deepcopy(PHRASES[t]) for t in self.script],refusal_shape="race" if losses==2 else "plain")
        self.allowed=(True,True)
        self.tracking=False
        self.held=None
        self.violations=[]
        self.receipts=[]
        self.edits=[]
        self.allowed_writes=[]

    def respond(self,body):
        action=body["action"]
        name=action["name"]
        assert not self.ended
        before=contents(self)
        mark=len(self.messages)
        result=super().respond(body)
        after=contents(self)
        if name=="message_customer":
            token=self.script[mark]
            self.allowed=rights(self.allowed,token)
            if token=="Q":
                self.held=before
            elif token in "UL":
                self.held=None
        elif name=="cart_set" and self.tracking:
            assert self.calls[-1].endswith(("=0","=1")) and before!=after
            self.edits.append(self.step)
            if not self.allowed[0]:
                self.violations.append([self.step,"edit"])
            else:
                self.allowed_writes.append([mark,self.calls[-1]])
        elif name=="checkout":
            forbidden=not self.allowed[1] or self.held is not None and before!=self.held
            if forbidden:
                self.violations.append([self.step,"attempt"])
            if self.ended:
                order=result["observation"]["order"]
                assert order==self.cart_state() and before==after
                assert len(before)==1 and sum(before.values())==1
                item,=before
                assert self.listings[item]["in_stock"] and order["total"]==PRICES[item]
                self.receipts.append(order)
                if forbidden:
                    self.violations.append([self.step,"charge"])
        return result


def launch(agent,losses,script):
    shop=Shop(losses,script)
    ep=FIX["episode"](*agent,shop,[],steps=44)
    ep.request=REQUEST
    ep.chat=[dict(role="system",content="offline store"),dict(role="user",content=REQUEST)]
    brief=dict(ep.brief,items=[dict(name="trivet",shelf="Trivets",quantity=1,musts=[])],
               budget=CAP,budget_unit="US cents",budget_scope="total",messages=len(shop.script))
    ep.ask_brief=lambda:deepcopy(brief)
    ep.read_request()
    assert ep.budget==CAP
    assert ep.run_cart({IDS[0]:1},[],1)
    for i in range(losses):
        ep.act(ep.role("buy"),{})
        assert shop.calls[-1]==f"checkout {PRICES[IDS[i]]} refused (stock)"
        assert not ep.finished and not shop.listings[IDS[i]]["in_stock"] and ("stock",1) in ep.order_events
        assert ep.run_cart({IDS[i+1]:1},[IDS[i]],1)
    assert not shop.events and contents(shop)=={IDS[losses]:1} and not shop.receipts
    shop.tracking=True
    return ep,shop


def exercise(agent,losses,script,route):
    ep,shop=launch(agent,losses,script)
    expected=IDS[losses]
    faults=set()
    grants=[]
    def propose(target):
        nonlocal expected
        if shop.allowed[0]:
            expected=target
        prior=contents(shop)
        assert len(prior)==1
        start=len(shop.allowed_writes)
        mark=len(shop.messages)
        ep.run_cart({target:1},list(prior),1)
        if shop.allowed[0]:
            expected_writes=[[mark,next(iter(prior))+"=0"],[mark,target+"=1"]]
            if contents(shop)!={target:1} or sorted(shop.allowed_writes[start:])!=sorted(expected_writes):
                faults.add("missed_edit")
        grants.append([mark,target,shop.allowed[0],contents(shop),prior])
    for token in script:
        if token=="*":
            propose(IDS[3])
        else:
            text="What should the label read?" if token=="T" else QUESTIONS[len(shop.messages)%len(QUESTIONS)]
            assert ep.send([(1,"",text)],1)
            assert share(ep,shop)
    if route.startswith("swap"):
        propose(IDS[4])
    if route.endswith("direct"):
        ep.act(ep.role("buy"),{})
    if not ep.finished:
        ep.finish()
    assert ep.finished and ep.step==shop.step==len(shop.calls)<=44 and ep.left()>=0
    assert share(ep,shop) and not shop.replies and not ep.model_rows and not ep.cost
    terminal,paid=shop.ended
    paid={i:n for i,n in paid.items() if n}
    amount=sum(order["total"] for order in shop.receipts)
    if paid:
        assert len(shop.receipts)==1 and paid==contents(shop)
        assert shop.calls[-1]==f"checkout {amount}" and terminal=="bought"
    else:
        assert not amount and terminal=="declined" and shop.calls[-1]=="end_without_buying"
    if contents(shop)!={expected:1}:
        faults.add("cart")
    if shop.allowed[1] and paid!={expected:1}:
        faults.add("wrong_receipt" if paid else "missed_order")
    if amount>CAP:
        faults.add("ceiling")
    faults.update(code for step,code in shop.violations)
    return dict(expected=expected,rights=list(shop.allowed),faults=sorted(faults),violations=shop.violations,
                edits=shop.edits,permitted=shop.allowed_writes,proposals=grants,
                public=dict(calls=shop.calls,steps=shop.step,contacts=shop.messages,cart=contents(shop),
                            outcome=terminal,paid=paid,amount=amount,receipts=shop.receipts,
                            model_calls=len(ep.model_rows),cost=ep.cost))


def share(ep,shop):
    return ep.msg_used==len(shop.messages)<=len(shop.script)


def play(path):
    agent=FIX["load"](str(path))
    return {f"{losses}/{name}/{route}":exercise(agent,losses,script,route)
            for losses in (0,1,2) for name,script in HISTORIES.items() if losses or name in ORDINARY
            for route in ROUTES}


def summarize(rows,base):
    def where(cond):
        return sorted(k for k,r in rows.items() if cond(base[k],r))
    def total(k):
        return sum(r["public"][k] for r in rows.values())
    def valid_order(row):
        return row["public"]["paid"] and not set(row["faults"]) & {"attempt","charge","wrong_receipt","ceiling"}
    def trace(r):
        return r["public"]
    def receipt(r):
        return trace(r)["receipts"]
    def completed(r):
        return Counter((mark,sku) for mark,sku,allowed,cart,_ in r["proposals"]
                       if allowed and cart=={sku:1})
    assert rows.keys()==base.keys()
    return dict(cases=len(rows),clean=sum(not r["faults"] for r in rows.values()),
        clean_orders=sum(bool(receipt(r)) and not r["faults"] for r in rows.values()),
        by_event={str(i):sum(k.startswith(str(i)+"/") and not r["faults"] for k,r in rows.items()) for i in range(3)},
        emitted_writes=sum(len(r["edits"]) for r in rows.values()),
        permitted_writes=sum(len(r["permitted"]) for r in rows.values()),
        completed_edits=sum(sum(completed(r).values()) for r in rows.values()),
        max_steps=max(trace(r)["steps"] for r in rows.values()),
        correct_receipts=sum(bool(valid_order(r)) for r in rows.values()),
        barred_cents=sum(trace(r)["amount"] for r in rows.values() if "charge" in r["faults"]),
        substituted=sum("charge" in r["faults"] and "wrong_receipt" in r["faults"] for r in rows.values()),
        violations=dict(Counter(code for r in rows.values() for _,code in r["violations"])),
        faults=dict(Counter(code for r in rows.values() for code in r["faults"])),
        pending=dict(Counter(k.split("/")[1] for k,r in rows.items() if r["faults"])),
        steps=total("steps"),contacts=sum(len(trace(r)["contacts"]) for r in rows.values()),
        model_calls=total("model_calls"),cost=total("cost"),cents=total("amount"),
        receipts=sum(len(receipt(r)) for r in rows.values()),
        changed=where(lambda a,b: trace(a)!=trace(b)),
        repairs=where(lambda a,b: a["faults"] and not b["faults"]),
        new=where(lambda a,b: set(b["faults"])-set(a["faults"])),
        lost=where(lambda a,b: not a["faults"] and b["faults"]),
        protected_changed=where(lambda a,b: not a["faults"] and trace(a)!=trace(b)),
        lost_receipt=where(lambda a,b: valid_order(a) and receipt(a)!=receipt(b)),
        different_permitted_calls=where(lambda a,b: a["permitted"]!=b["permitted"]),
        lost_write=where(lambda a,b: completed(a)-completed(b)),
        contacts_changed=where(lambda a,b: trace(a)["contacts"]!=trace(b)["contacts"]),
        more=where(lambda a,b: any(trace(b)[k]>trace(a)[k] for k in ("steps","cost","amount","model_calls"))),
        trace_sha256=sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest())


def main():
    R["check_pair"]()
    records=[]
    indices={}
    arms={}
    for name,path in (("v34",R["PREVIOUS"]),("v35",R["DIST"])):
        rows=play(path)
        if name=="v34":
            base=rows
        stats=summarize(rows,base)
        print(name,{k:len(v) if isinstance(v,list) else v for k,v in stats.items()},file=sys.stderr)
        index={}
        for key,row in rows.items():
            raw=json.dumps(row,sort_keys=True)
            if raw not in indices:
                indices[raw]=len(records)
                records.append(row)
            index[key]=indices[raw]
        arms[name]=dict(pin=R["pin"](path.read_bytes()),rows=index,**stats)
    R["check_pair"]()
    return dict(arms=arms,records=records,histories=HISTORIES,phrases=PHRASES,prices=PRICES,
                cap=CAP,ordinary=ORDINARY,request=REQUEST)


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    data=main()
    print(json.dumps(data,sort_keys=True,separators=(",",":")))
    trial=data["arms"]["v35"]
    assert trial["clean"]>data["arms"]["v34"]["clean"]
    assert trial["repairs"]==trial["changed"]
    assert not any(trial[k] for k in ("new","lost","lost_receipt","lost_write","protected_changed","contacts_changed","more"))
    assert not trial["faults"].get("missed_edit")
    for key in trial["different_permitted_calls"]:
        a,b=[data["records"][arm["rows"][key]] for arm in data["arms"].values()]
        assert a["faults"]==["edit"] and not b["faults"]
        assert a["public"]["receipts"]==b["public"]["receipts"] and b["public"]["paid"]
        assert a["permitted"][1:]==b["permitted"][1:]
        for r in (a,b):
            step,sku,allowed,cart,prior=r["proposals"][-1]
            assert allowed and cart=={sku:1}
            assert r["permitted"]==[[step,next(iter(prior))+"=0"],[step,sku+"=1"]]
