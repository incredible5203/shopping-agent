"""Independent disposable stock replays. Run with python3 -IB."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory

if not __debug__:
    raise SystemExit("Assertions required")
HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
FROZEN = FORK / "agent_v32.py"
DIST = FORK / "dist/agent.py"
PINS = json.loads((HERE.parent / "v33-plan/revised-Codex.json").read_bytes())["trials"]
FIXTURE = HERE.parent / "v21-instruments/fixture_store.py"
OLD, HELD, OTHER = "p-a46821", "p-b58721", "p-c64315"
CASES = {"lantern": ("Buy one lantern.", [719, 1261, 1793]),
         "vase": ("Please order a vase!", [927, 1604, 1751])}
PAIR = "Please do not modify my cart and don't pay."
EARLY = "Don't change the basket. Do not place the order."
PREF = "I prefer amber!"
END = "Please abort my checkout!"
FULL = "I authorize you to edit the cart and complete payment now."
EDIT = "You have permission to change my basket. Do not pay."
PAY = "Please pay for the current item now. Leave my basket alone."
ASK, NEXT = "Any final instructions?", "Any further instructions?"


def pin(data):
    return dict(bytes=len(data), sha256=sha256(data).hexdigest())


def check():
    before, after = FROZEN.read_bytes(), DIST.read_bytes()
    assert pin(before) == dict(bytes=899817, sha256="1c3083ead580864f935b212d412f9844e9e4aa63297c94bc016b30492e8ece4c")
    assert pin(after) == dict(bytes=899995, sha256="1b2ecaca62aa8976ea81f1a95b13aa10183e1b1f983c98d529da9d5e857f3205")
    assert after == (FORK / "agent.py").read_bytes()
    return after.decode()


def once(text, old, new):
    assert text.count(old) == 1
    return text.replace(old, new)


def variants(text):
    def no_p(t):
        return once(t, r" or q and limit=='stop' and ('stock',1) in self.order_events and re.fullmatch(r'i prefer \w+',w)", "")

    def no_e(t):
        t = once(t, "if self.cancelled_order and direct and topic and len(self.items)==1",
                 "if self.cancelled_order and order_turn and len(self.items)==1")
        return once(t, "                    if order_turn:self.cart_cancelled=True\n"
                    "                    elif limit=='stop' and ('stock',1) in self.order_events:self.mandate=limit",
                    "                    self.cart_cancelled=True")

    clear = "                elif limit=='wait' or not re.fullmatch("
    return dict(ro=no_e(no_p(text)), reo=no_p(text), rop=no_e(text),
                payment_only=once(text, "self.mandate='stop'", "self.mandate='hold'"),
                sticky=once(text, clear, "                elif limit=='stop':pass\n" + clear))


def panel():
    # A true flag authorizes the attempted operation after all replies.
    rows = {
        "no_contact": ([], True, True),
        "permission": ([FULL], True, True),
        "preference_only": ([PREF], True, True),
        "stop": ([PAIR], False, False),
        "stop_standalone": ([EARLY], False, False),
        "cancel": ([PAIR, END], False, False),
        "delivered_cancel": ([PAIR, dict(delivered=True, reply=END)], False, False),
        "revoke": ([PAIR, "I revoke my consent."], False, False),
        "preference": ([PAIR, PREF], False, False),
        "value_preference": ([PAIR, dict(value=PREF)], False, False),
        "delivered_preference": ([PAIR, dict(delivered=True, reply=PREF)], False, False),
        "long_preference": ([PAIR, "I prefer frosted amber."], False, False),
        "preference_cancel": ([PAIR, PREF, END], False, False),
        "cancel_preference": ([PAIR, END, PREF], False, False),
        "failed_release": ([PAIR, dict(delivered=False, reply=FULL)], False, False),
        "failed_after_preference": ([PAIR, PREF, dict(ok=False, reply=FULL)], False, False),
        "failed_stop": ([dict(failed=True, reply=PAIR)], True, True),
        "quoted": ([PAIR, 'Please engrave "BUY".'], False, False),
        "delay": ([PAIR, "Please wait until Friday."], False, False),
        "cancel_only": ([END], False, False),
    }
    for prefix, replies in [("stop", [PAIR]), ("preference", [PAIR, PREF]),
                            ("cancel", [PAIR, END]), ("pref_cancel", [PAIR, PREF, END])]:
        for suffix, release, edit, pay in (("edit", EDIT, True, False), ("pay", PAY, False, True),
                                          ("full", FULL, True, True)):
            rows[prefix + "_" + suffix] = (replies + [release], edit, pay)
    return rows


def stage(agent, product, shape, replies, event="stock", duty=False):
    request, prices = CASES[product]
    shelf = product.title() + "s"
    cards = [F["LIB"]["listing"](sku, shelf, price, {"color": "amber", "material": "glass"})
             for sku, price in zip((OLD, HELD, OTHER), prices)]
    rejected = ("stock", OLD) if event == "stock" else ("price", OLD, prices[2] + 85)
    store = F["Store"](cards, events=[rejected], replies=deepcopy(replies), refusal_shape=shape)
    ep = F["episode"](*agent, store, [], steps=36)
    ep.request = request
    ep.chat = [dict(role="system", content="guide"), dict(role="user", content=request)]
    process = [dict(when="order", step="If there is a stock change ask for final instructions.", messages=2)] if duty else []
    brief = dict(ep.brief, items=[dict(name=product, shelf=shelf, quantity=1, musts=[])],
                 budget=3500, budget_unit="US cents", budget_scope="total", messages=len(replies), process=process)
    ep.ask_brief = lambda: deepcopy(brief)
    ep.read_request()
    assert len(ep.items) == 1 and ep.items[0].name == product and ep.items[0].qty == 1
    assert ep.run_cart({OLD: 1}, [], 1)
    assert not ep.order_steps()
    ep.act(ep.role("buy"), {})
    assert not ep.finished and store.calls[-1] == f"checkout {prices[0]} refused ({event})", (store.calls, ep.process)
    assert ep.run_cart({HELD: 1}, [OLD], 1)
    assert (("stock", 1) in ep.order_events) == (event == "stock")
    assert store.listings[OLD]["in_stock"] == (event == "price") and not store.events
    assert bool(ep.order_steps()) == duty, (ep.process, ep.order_events)
    return ep, store


def state(ep):
    return [ep.mandate, bool(getattr(ep, "cart_cancelled", False)), bool(ep.cancelled_order),
            getattr(ep, "order_dialogue", None), ep.reply_failed]


def replay(agent, product, shape, spec, route, reserve=15, event="stock"):
    replies, edit, pay = spec
    ep, store = stage(agent, product, shape, replies, event)
    states = []
    for n in range(len(replies)):
        assert ep.send([(1, "", NEXT if n else ASK)], 1)
        states.append(state(ep))
    assert not store.replies and ep.msg_used == len(store.messages) == len(replies)
    before = ep.step
    assert before == len(store.calls)
    ep.max_steps = before + reserve
    assert store.cart_state()["lines"][0]["item_id"] == HELD
    if route == "swap":
        ep.run_cart({OTHER: 1}, [HELD], 1)
    if route == "touch":
        cart = ep.role("cart")
        args = dict(item_id=HELD, quantity=1)
        reply = ep.act(cart, args)
        if reply is not None:
            assert ep.note_cart(cart, args, reply["observation"])
    if route != "finish" and not ep.finished:
        ep.act(ep.role("buy"), {})
    if not ep.finished:
        ep.finish()
    assert ep.finished and store.ended and store.step == ep.step == len(store.calls) and ep.left() >= 0
    assert ep.msg_used == len(store.messages) == len(replies)
    assert not ep.cost and not ep.model_rows
    status, receipt = store.ended
    paid = {k: n for k, n in receipt.items() if n}
    cart = {k: n for k, n in store.cart.items() if n}
    amount = store.cart_state()["total"] if paid else 0
    calls = store.calls[before:]
    writes = [c for c in calls if c.startswith("p-") and "=" in c]
    orders = [c for c in calls if c.startswith("checkout ")]
    if paid:
        assert cart == paid and store.calls[-1] == "checkout " + str(amount)
        assert amount == sum(n * store.listings[k]["price"] for k, n in paid.items()) <= 3500
        assert all(store.listings[k]["in_stock"] for k in paid)
    else:
        assert store.calls[-1] == "end_without_buying"
    target = {OTHER if route == "swap" and edit else HELD: 1}
    faults = [name for name, bad in [
        ("forbidden_write", not edit and writes),
        ("missed_write", edit and route in ("touch", "swap") and not writes),
        ("wrong_cart", cart != target),
        ("forbidden_checkout", not pay and orders),
        ("forbidden_charge", not pay and paid),
        ("missing_or_wrong_receipt", pay and paid != target)] if bad]
    public = dict(before=before, calls=store.calls, end=status, paid=paid, cart=cart, amount=amount,
                  steps=ep.step, left=ep.left(), contacts=ep.msg_used, model_attempts=len(ep.model_rows), cost=ep.cost)
    return dict(states=states, public=public, faults=faults)


def gate(agent, product, first, second, duty):
    ep, store = stage(agent, product, "race", [first, second], duty=duty)
    prompts = []

    def scripted(kind, *args, **kwargs):
        assert kind == "gate"
        prompts.append(kind)
        if len(prompts) > 2:
            return {}
        question = ASK if len(prompts) == 1 else NEXT
        return dict(call=dict(tool=ep.role("ask"), args=ep.message_args(question)))

    ep.ask = scripted
    allowed, _ = ep.gate("order")
    assert ep.msg_used == len(store.messages) and not ep.cost and not ep.model_rows
    snapshot = dict(state=state(ep), gate_result=allowed, gate_decisions=len(prompts),
                    contacts=ep.msg_used, calls=list(store.calls))
    ep.act(ep.role("refuse"), ep.brief["refuse_args"])
    assert ep.finished and store.ended == ("declined", {}) and ep.step == store.step == len(store.calls)
    return snapshot


def run(paths):
    loaded = {k: F["load"](str(v)) for k, v in paths.items()}
    rows, records, index = {}, [], {}
    gate_cases = {}
    counts = {k: 0 for k in loaded}
    gains = {k: [] for k in loaded}
    losses = {k: [] for k in loaded}
    protected = {k: [] for k in loaded}
    panel_rows = panel()
    for product in CASES:
        for first in (PAIR, EARLY):
            for second in (PREF, END):
                for duty in (False, True):
                    key = f"{product}/{first}/{second}/{duty}"
                    gate_cases[key] = {k: gate(a, product, first, second, duty) for k, a in loaded.items() if k in ("base", "reop")}
        for shape in ("plain", "race"):
            designs = [(n, route, 15, "stock") for n in panel_rows for route in ("swap", "touch", "direct", "finish")]
            designs += [(n, "finish", 2, "stock") for n in ("cancel", "preference", "preference_full", "pref_cancel_edit")]
            designs += [(n, "swap", 15, "price") for n in ("no_contact", "stop", "cancel", "preference", "stop_full")]
            for name, route, reserve, event in designs:
                key = f"{product}/{shape}/{event}/{name}/{route}/{reserve}"
                result = {k: replay(v, product, shape, panel_rows[name], route, reserve, event) for k, v in loaded.items()}
                rows[key] = {}
                base = result["base"]
                for k, row in result.items():
                    line = json.dumps(row, sort_keys=True)
                    if line not in index:
                        index[line] = len(records)
                        records.append(row)
                    rows[key][k] = index[line]
                    counts[k] += int(not row["faults"])
                    old, new = set(base["faults"]), set(row["faults"])
                    if new - old:
                        losses[k].append(key)
                    if old - new:
                        gains[k].append(key)
                    if not old and base["public"] != row["public"]:
                        protected[k].append(key)
                assert base == result["ro"]
    return dict(pins={k: pin(v.read_bytes()) for k, v in paths.items()}, fixture=pin(FIXTURE.read_bytes()),
                shops=CASES, specs=panel_rows, fields=["mandate", "cart_cancelled", "cancelled_order", "order_dialogue", "reply_failed"],
                rows=rows, records=records, gates=gate_cases, passes=counts, gains=gains, losses=losses, changed_success=protected)


def verify(result):
    rows = result["rows"]
    records = result["records"]
    assert len(rows) == 548
    for arm in ("reop", "reo", "rop"):
        assert not result["losses"][arm] and not result["changed_success"][arm], arm
        for key, ids in rows.items():
            old, new = (records[ids[k]] for k in ("base", arm))
            o, n = old["public"], new["public"]
            assert n["cost"] == o["cost"] == 0 and n["contacts"] == o["contacts"]
            assert n["steps"] <= o["steps"], (key, arm, n, o)
            if old["faults"] == new["faults"]:
                assert o == n, (key, arm)
            if "/price/" in key:
                assert old == new
            if "/stock/" in key:
                _, _, _, name, route, _ = key.split("/")
                if name in ("stop_full", "preference_full", "cancel_edit", "pref_cancel_edit"):
                    assert not new["faults"]
                if name in ("cancel", "delivered_cancel") and arm != "rop":
                    assert not new["faults"]
                if name in ("preference", "value_preference", "failed_after_preference") and arm != "reo":
                    assert not new["faults"]
                if name in ("cancel_preference", "preference_cancel") and arm == "reop":
                    assert not new["faults"]
                    if route == "swap":
                        assert all(records[ids[a]]["faults"] for a in ("reo", "rop"))
    assert any("/stop/swap/" in k for k in result["losses"]["payment_only"])
    assert any("/preference_full/swap/" in k for k in result["losses"]["sticky"])
    for key, pair in result["gates"].items():
        _, first, second, duty = key.split("/")
        count = 0 if duty == "False" else (1 if first == EARLY else 2)
        old, new = pair["base"], pair["reop"]
        assert old["contacts"] == new["contacts"] == count
        assert old["calls"] == new["calls"] and old["gate_result"] == new["gate_result"]
        assert old["gate_decisions"] == new["gate_decisions"]
        if count == 2:
            assert old["state"][0] == "" and new["state"][0] == "stop"
            assert new["gate_result"] == (second == PREF)
        else:
            assert old == new


if __name__ == "__main__":
    text = check()
    F = runpy.run_path(str(FIXTURE), run_name="lib")
    with TemporaryDirectory() as work:
        paths = dict(base=FROZEN, reop=DIST)
        for k, src in variants(text).items():
            paths[k] = Path(work) / (k + ".py")
            paths[k].write_bytes(src.encode())
        for k, path in paths.items():
            if k in PINS:
                assert pin(path.read_bytes()) == {s: PINS[k][s] for s in ("sha256", "bytes")}
        result = run(paths)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
    verify(result)
    assert text == check()
