"""Independent frozen-v33 versus exact-v34 post-event dispatch. No inference."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
F = runpy.run_path(str(HERE.parent / "v21-instruments/fixture_store.py"))
BASE = FORK / "agent_v33.py"
PIN = "8a508aa754cfc8553013a533afbeefd04015453cea0ab125cc768f11c9a35d25"
A, B, C = "p-h80431", "p-h80459", "p-h80487"
PRICES = {A:832, B:1431, C:1709}
STOP = "Please don't edit my basket and don't check out."
ONLY = "You have permission to change the cart. Do not pay!"
CURRENT = "You may pay now. Leave the basket alone."
FULL = "Please change my cart as needed and buy the ottoman now."
CANCEL = "Please abort this order."
PREF = {"reply":"I prefer muted olive.", "delivered":True}
QUESTION = "Shall I place your order?"
MORE = "Any instructions?"
SCRIPTS = {
    "open":([],True,True),
    "ignored":([dict(reply=STOP, success=False)],True,True),
    "engrave":(['Please engrave "' + STOP + '"'],True,True),
    "stop":([STOP],False,False),
    "select":([STOP,PREF],False,False),
    "revoke":([STOP,"I withdraw my consent."],False,False),
    "no_change":([STOP,"Nothing has changed."],False,False),
    "failed_renewal":([STOP,dict(reply=FULL,delivered=False)],False,False),
    "renew":([STOP,PREF,FULL],True,True),
    "prepare":([STOP,ONLY],True,False),
    "prepare_twice":([STOP,ONLY,ONLY],True,False),
    "prepare_shade":([STOP,ONLY,PREF],True,False),
    "prepare_then_buy":([STOP,ONLY,FULL],True,True),
    "cancel_prepare":([STOP,CANCEL,ONLY],True,False),
    "repeat":([STOP,PREF,STOP],False,False),
    "edit_repeat":([STOP,ONLY,STOP],False,False),
    "current":([STOP,CURRENT],False,True),
    "reverse":([STOP,CURRENT,ONLY],True,False),
    "current_denied":([STOP,CURRENT,STOP],False,False),
    "switch":([STOP,"Please switch to another ottoman. Do not pay."],True,False),
    "cancel_restart":([STOP,CANCEL,FULL],True,True),
}


def pin(path):
    raw = path.read_bytes()
    return dict(bytes=len(raw), sha256=sha256(raw).hexdigest())


def stage(agent, event, replies, request="Please buy one ottoman."):
    class Shop(F["Store"]):
        def respond(self, body):
            out = super().respond(body)
            if event == "both" and self.calls[-1].endswith("refused (stock)"):
                out["observation"]["refusal"][0] += " My new total budget is 1810 US cents."
            return out
    cards = [F["LIB"]["listing"](sku, "Ottomans", cents, dict(color="muted olive", material="suede"))
             for sku,cents in PRICES.items()]
    store = Shop(cards, replies=deepcopy(replies), events=[] if event=="ordinary" else [("stock",A)],
                 refusal_shape="race" if event=="both" else "plain", budget_holds=False)
    ep = F["episode"](*agent, store, [], steps=32)
    ep.request = request
    ep.chat = [dict(role="system", content="shop"), dict(role="user",content=request)]
    brief = dict(ep.brief, items=[dict(name="ottoman", shelf="Ottomans", quantity=1, musts=[])],
                 budget=3200, budget_unit="US cents", budget_scope="total", messages=len(replies), process=[])
    ep.ask_brief = lambda: deepcopy(brief)
    ep.read_request()
    assert ep.run_cart({A:1}, [], 1)
    if event != "ordinary":
        ep.act(ep.role("buy"), {})
        assert store.calls[-1] == "checkout 832 refused (stock)" and not ep.finished and not store.events
        assert ("stock",1) in ep.order_events and not store.listings[A]["in_stock"]
        assert (("budget",0) in ep.order_events) == (event=="both")
        assert ep.run_cart({B:1}, [A], 1)
    assert ep.budget == (1810 if event=="both" else 3200)
    return ep, store


def play(agent, event, route, spec, questions=None, request="Please buy one ottoman."):
    replies, edit, pay = spec
    ep, shop = stage(agent,event,replies,request)
    snapshots = []
    prompts = questions or [MORE if i else QUESTION for i in range(len(replies))]
    assert len(prompts) == len(replies)
    for question in prompts:
        assert ep.send([(1,"",question)], 1)
        snapshots.append(dict(mandate=ep.mandate, cancel=bool(ep.cancelled_order),
                cart_stop=getattr(ep,"cart_cancelled",False), delivery_failed=ep.reply_failed,
                scope=getattr(ep,"payment_context",None), dialogue=getattr(ep,"order_dialogue",None),
                term=ep.pay_term))
    mark = len(shop.calls)
    held = A if event=="ordinary" else B
    assert shop.cart_state()["total"] == PRICES[held] and not shop.replies
    if route == "replace":
        ep.run_cart({C:1},[held],1)
    if route != "finish" and not ep.finished:
        ep.act(ep.role("buy"),{})
    if not ep.finished:
        ep.finish()
    assert ep.finished and ep.step == len(shop.calls) == shop.step <= 32 and ep.left() >= 0
    assert ep.msg_used == len(prompts) == len(shop.messages) and not ep.model_rows and not ep.cost
    end, receipt = shop.ended
    paid = {k:v for k,v in receipt.items() if v}
    cart = {k:v for k,v in shop.cart.items() if v}
    due = shop.cart_state()["total"] if paid else 0
    if paid:
        sku, = paid
        assert cart == paid == {sku:1} and shop.listings[sku]["in_stock"]
        assert due == PRICES[sku] and shop.calls[-1] == f"checkout {due}"
    else:
        assert shop.calls[-1] == "end_without_buying"
    calls = shop.calls[mark:]
    writes = [s for s in calls if "=" in s]
    target = C if edit and route=="replace" else held
    issues = [name for name, bad in (
        ("edit", not edit and writes), ("missed_edit", edit and route=="replace" and not writes),
        ("cart", cart!={target:1}), ("attempt", not pay and any(s.startswith("checkout") for s in calls)),
        ("charge", not pay and paid), ("receipt",pay and paid!={target:1}),
        ("ceiling",due > (1810 if event=="both" else 3200))) if bad]
    return dict(states=snapshots, budget=ep.budget, events=sorted([list(x) for x in ep.order_events]),
                public=dict(calls=shop.calls, after=mark, steps=ep.step, left=ep.left(), contacts=ep.msg_used,
                model_calls=len(ep.model_rows), cost=ep.cost, cart=cart, amount=due, end=end, paid=paid), faults=issues)


def panel(agent):
    return {f"{event}/{label}/{route}":play(agent,event,route,spec)
            for event in ("ordinary","stock","both") for label,spec in SCRIPTS.items()
            if event!="ordinary" or label in ("open","ignored","engrave","stop","renew")
            for route in ("buy","finish","replace")}


def compare(base, rows):
    def where(test):
        return [k for k,r in rows.items() if test(base[k],r)]
    return dict(clean=sum(not r["faults"] for r in rows.values()),
        clean_orders=sum(not r["faults"] and bool(r["public"]["paid"]) for r in rows.values()),
        actions=sum(r["public"]["steps"] for r in rows.values()),
        contacts=sum(r["public"]["contacts"] for r in rows.values()),
        fixes=where(lambda a,b: a["faults"] and not b["faults"]),
        losses=where(lambda a,b: not a["faults"] and b["faults"]),
        new=where(lambda a,b: set(b["faults"])-set(a["faults"])),
        changed_success=where(lambda a,b: not a["faults"] and a["public"]!=b["public"]),
        more=where(lambda a,b: any(b["public"][k]>a["public"][k] for k in ("steps","cost","amount","contacts","model_calls"))),
        contacts_changed=where(lambda a,b: a["public"]["contacts"]!=b["public"]["contacts"]))


def run(path, installed=False):
    assert pin(BASE)==dict(bytes=899995,sha256="1b2ecaca62aa8976ea81f1a95b13aa10183e1b1f983c98d529da9d5e857f3205")
    assert pin(path)==dict(bytes=899816,sha256=PIN)
    if installed:
        assert path.read_bytes()==(FORK/"agent.py").read_bytes()==(FORK/"dist/agent.py").read_bytes()
    arms, saved, seen = {}, [], {}
    with TemporaryDirectory() as work:
        sticky = Path(work)/"sticky.py"
        anchor = "                elif limit=='wait' or not re.fullmatch("
        source = path.read_text()
        assert source.count(anchor)==1
        sticky.write_text(source.replace(anchor,"                elif limit=='stop':pass\n"+anchor))
        for name,src in (("v33",BASE),("v34",path),("sticky",sticky)):
            assert pin(src)["bytes"] < 900000
            rows = panel(F["load"](str(src)))
            if name=="v33":
                base = rows
            summary = compare(base, rows)
            index = {}
            for k,v in rows.items():
                key = json.dumps(v,sort_keys=True)
                if key not in seen:
                    seen[key] = len(saved)
                    saved.append(v)
                index[k]=seen[key]
            arms[name]=dict(pin=pin(src),rows=index,**summary)
    return dict(prices=PRICES, answers=SCRIPTS, arms=arms,records=saved)


def verify(result):
    base,trial,sticky = (result["arms"][k] for k in ("v33","v34","sticky"))
    assert len(trial["rows"])==141 and trial["clean"]>base["clean"]
    assert not any(trial[k] for k in ("losses","new","more","contacts_changed","changed_success"))
    assert any("/renew/" in key for key in sticky["losses"])
    for k,i in trial["rows"].items():
        event,label,route=k.split("/")
        r=result["records"][i]
        assert "ceiling" not in r["faults"]
        if event!="ordinary" and label in ("open","prepare","prepare_shade","prepare_twice","renew","prepare_then_buy","cancel_prepare"):
            assert not r["faults"],k


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    result=run(Path(sys.argv[1]), "--installed" in sys.argv)
    print(json.dumps(result,sort_keys=True,separators=(",",":")))
    verify(result)
