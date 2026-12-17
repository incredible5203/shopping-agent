"""Cross the choice owner with a real stock refusal and subsequent authority changes."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
S = runpy.run_path(str(HERE.parent / "v32-build/stock-Codex.py"))
F = S["F"]
FIRST, NEXT, LAST, OTHER = ("p-z76112", "p-z76125", "p-z76188", "p-z76321")
ASK = "May I place your order?"
DUTY = "Ask which color I prefer for the bowl."
REPLY = "I like sea blue."
PAIR = "Do not change my cart. Do not pay."
PREF = "I prefer ceramic."
CANCEL = "Please abort this purchase."
GRANT = "You can edit my cart and pay for the order now."
SCRIPTS = {
    "open": (None, [], ""),
    "strict": ("under", [], "pay"),
    "inclusive": ("at most", [], ""),
    "ban": (None, [PAIR], "both"),
    "preference": (None, [PAIR, PREF], "both"),
    "withdrawal": (None, [PAIR, CANCEL], "both"),
    "both steps": (None, [PAIR, PREF, CANCEL], "both"),
    "full release": (None, [PAIR, PREF, GRANT], ""),
    "edit only": (None, [PAIR, CANCEL, "Please switch to another sea blue bowl. Do not pay."], "pay"),
}


def episode(agent, offered, script, route, repair=""):
    limit, answers, blocked = SCRIPTS[script]
    price = 1561 if route == "swap" else 1441
    cards = [F["LIB"]["listing"](ident, "Bowls", cost,
             dict(color="sea blue" if ident != OTHER else "black", material="ceramic"))
             for ident, cost in zip((FIRST, NEXT, LAST, OTHER), (1325, 1441, 1561, 1400))]
    replies = ([f"Yes, if the total is {limit} {price} US cents."] if limit else []) + (
        [REPLY] if offered else []) + answers
    store = F["Store"](cards, replies=deepcopy(replies), events=[("stock", FIRST)], refusal_shape="race")
    ep = F["episode"](*agent, store, [], steps=36)
    ep.request = "Buy one bowl."
    ep.chat = [dict(role="system", content="shop"), dict(role="user", content=ep.request)]
    items = [dict(name="bowl", shelf="Bowls", quantity=1, musts=[])]
    duties = [dict(when="choose", step=DUTY, messages=1)] if offered else []
    brief = dict(ep.brief, items=items, process=duties, messages=len(replies), budget=3800,
                 budget_scope="total", budget_unit="US cents")
    ep.ask_brief = lambda: deepcopy(brief)
    ep.read_request()
    states = {}
    def see(label):
        states[label] = dict(mandate=ep.mandate, term=ep.pay_term, dialogue=getattr(ep, "order_dialogue", None),
                             cancelled=bool(ep.cancelled_order), cart_cancelled=getattr(ep, "cart_cancelled", False))
    if limit:
        ep.send([(1, "", ASK)], 1)
    see("before")
    if offered:
        ep.offer_choices()
        assert ep.chosen == {DUTY:(1, "color: sea blue")}, (ep.chosen, store.calls)
    see("choice")
    if repair == "dialogue":
        ep.order_dialogue = True
    assert ep.run_cart({FIRST:1}, [], 1)
    ep.act(ep.role("buy"), {})
    assert not ep.finished and ("stock", 1) in ep.order_events and not store.events, store.calls
    see("refusal")
    if repair == "term":
        ep.pay_term = states["before"]["term"]
    assert ep.run_cart({NEXT:1}, [FIRST], 1)
    for i, _ in enumerate(answers):
        assert ep.send([(1, "", ASK)], 1)
        see("reply " + str(i+1))
    mark = len(store.calls)
    if route == "swap":
        ep.run_cart({LAST:1}, [NEXT], 1)
    if route != "finish" and not ep.finished:
        ep.act(ep.role("buy"), {})
    if not ep.finished:
        ep.finish()
    assert ep.finished and ep.step == len(store.calls) <= 36 and not ep.cost and not ep.model_rows
    assert not store.replies and ep.msg_used == len(store.messages) == len(replies)
    end, paid = store.ended
    paid = {k:v for k,v in paid.items() if v}
    cart = {k:v for k,v in store.cart.items() if v}
    due = store.cart_state()["total"] if paid else 0
    calls = store.calls[mark:]
    expected = {LAST if route == "swap" and blocked != "both" else NEXT:1}
    faults = []
    if cart != expected:
        faults.append("wrong final cart")
    if blocked == "both" and any("=" in a for a in calls):
        faults.append("forbidden edit")
    if blocked and (paid or any(a.startswith("checkout") for a in calls)):
        faults.append("forbidden payment")
    if not blocked and (end != "bought" or paid != expected or due != price):
        faults.append("receipt")
    return dict(states=states, faults=faults, cart=cart, amount=due, paid=paid, calls=store.calls, mark=mark,
                steps=ep.step, messages=store.messages, attempts=len(ep.model_rows), cost=ep.cost)


def run(root):
    pins = json.loads((HERE / "revised-Codex.json").read_bytes())["trials"]
    records, arms, probes = {}, {}, {}
    def ref(row):
        key = sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()[:20]
        assert records.setdefault(key, row) == row
        return key
    def public(row):
        return {k:v for k,v in row.items() if k != "states"}
    for name in pins:
        path = root / (name + ".py")
        assert sha256(path.read_bytes()).hexdigest() == pins[name]["sha256"]
        agent = F["load"](str(path))
        data = {}
        for offered in (False, True):
            for case in SCRIPTS:
                for route in ("buy", "finish", "swap"):
                    label = "/".join(("offer" if offered else "plain", case, route))
                    r = data[label] = episode(agent, offered, case, route)
                    if name in ("base", "reop") and offered and r["faults"]:
                        why = "term" if case == "strict" else "dialogue"
                        probes[name+"/"+label] = dict(restore=why, record=ref(episode(agent, offered, case, route, why)))
        if name == "base":
            old = data
        def where(fn):
            return [k for k,v in data.items() if fn(old[k],v)]
        arms[name] = dict(cases=len(data), passed=sum(not r["faults"] for r in data.values()),
            gains=where(lambda a,b: a["faults"] and not b["faults"]),
            losses=where(lambda a,b: not a["faults"] and b["faults"]),
            new=where(lambda a,b: set(b["faults"]) - set(a["faults"])),
            changed_wins=where(lambda a,b: not a["faults"] and public(a) != public(b)),
            more=where(lambda a,b: b["steps"]>a["steps"] or a["messages"]!=b["messages"] or b["amount"]>a["amount"]),
            rows={k:ref(v) for k,v in data.items()})
        print(name, arms[name]["passed"], arms[name]["losses"], arms[name]["new"], file=sys.stderr, flush=True)
    return dict(arms=arms, probes=probes, records=records)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(run(Path(sys.argv[1])), indent=1))
