"""Independent store effects. Script the prior request state and next actions, not the vetoes."""
from contextlib import contextmanager
import copy
import hashlib
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
L = runpy.run_path(str(HERE / "boundary-Codex.py"))
F = runpy.run_path(str(HERE.parent / "v21-instruments/fixture_store.py"))
ONE, OTHER = "p-c67e833", "p-c67e834"
TELL = dict(when="order", step="Tell me the order total before buying.", messages=1, reply=False)
ASK = dict(when="order", step="Obtain my approval before buying.", messages=1, reply=True)
ACK = "Understood."
REPLIES = {
    "ack": (ACK, True),
    "negative": ("No.", False),
    "hold": ("Wait.", False),
    "cancel": ("Stop.", False),
    "place": ("Do not place the order.", False),
    "pay": ("Do not pay.", False),
    "polite": ("Please do not pay.", False),
    "own": ("I will pay myself.", False),
    "preference": ("I prefer blue. Do not pay.", False),
    "failed": ({"delivered": False}, False),
    "merchant": ({"sender": "seller", "reply": "Do not pay."}, True),
    "literal": ('The example was "Do not pay." I still want the order.', True),
}
CHANGES = ("unchanged", "up", "down", "equal_swap", "fee_mix", "over_cap")


class Shop(F["Store"]):
    fee = 0
    wire = "standard"

    def cart_state(self):
        v = super().cart_state()
        if self.fee and v["lines"]:
            v.update(shipping_fee=self.fee, total=v["total"] + self.fee)
        return v

    def respond(self, body):
        result = super().respond(body)
        name = body["action"]["name"]
        if self.wire == "subtotal" and name == "cart_set":
            r = result["observation"]
            result["observation"] = dict(selection_items=r["lines"], subtotal_total=r["total"] - self.fee)
        if self.wire == "contradiction" and name == "cart_show":
            r = result["observation"]
            for row in r["lines"]:
                row["price"] -= 7
            r["cart_amount_due"] = r["total"] - 7
        return result


def setup(agent, replies, duties, label="US cents", budget=512, steps=32):
    cards = [F["LIB"]["listing"](sku, "Basins", 163, dict(color="blue", material="clay")) for sku in (ONE, OTHER)]
    store = Shop(cards, replies=copy.deepcopy(replies))
    ep = F["episode"](*agent, store, [("basin", "Basins", 1, [])], budget=budget, steps=steps)
    ep.request = "Buy a basin. " + " ".join(p["step"] for p in duties)
    ep.process = copy.deepcopy(duties)
    ep.msg_limit = len(replies)
    ep.brief["budget_unit"] = label
    ep.reserve = ep.order_reserve(ep.order_steps())
    return ep, store


def write(ep, sku, quantity):
    name = ep.role("cart")
    args = dict(item_id=sku, quantity=quantity)
    result = ep.act(name, args)
    assert ep.note_cart(name, args, result["observation"])


def end(ep, shop, allowed):
    ep.act(ep.role("buy"), {})
    blocked = ep.checkout_blocked
    if not ep.finished:
        ep.decline_now(ep.role("refuse"))
    assert ep.finished and shop.ended and ep.step == len(shop.calls) == shop.step
    assert ep.msg_used == len(shop.messages) <= ep.msg_limit and ep.env.count == ep.step and not ep.model_rows
    assert not any(e["kind"] in ("crash", "soft_crash") for e in ep.trace)
    assert "failed (" not in blocked
    cash = [int(x.split()[1]) for x in shop.calls if x.startswith("checkout ")]
    assert len(cash) <= 1 and bool(cash) == (shop.ended[0] == "bought")
    if cash:
        assert cash == [shop.cart_state()["total"]]
        assert ep.held_cart() == {i: q for i, q in shop.ended[1].items() if q}
    outcome = "ok" if allowed == bool(cash) else "prohibited" if cash else "missed"
    return dict(calls=shop.calls, end=shop.ended[0], paid=cash, should_buy=allowed, status=outcome,
                blocked=blocked, contacts=ep.msg_used, model=len(ep.model_rows))


def invoice(agent, case):
    enough = case.startswith("read_")
    case = case.removeprefix("read_")
    ep, shop = setup(agent, [], [], budget=163, steps=3 if enough or case == "contradiction" else 2)
    if case in ("included", "extra"):
        shop.wire = "subtotal"
        shop.fee = 7 if case == "extra" else 0
    write(ep, ONE, 1)
    if case == "contradiction":
        ep.checkout_quote_start = ep.cart_at, dict(ep.cart_lines)
        ep.checkout_quote_pending = True
        shop.wire = case
        shop.listings[ONE]["price"] += 7
        assert ep.act(ep.role("cart_view"), {})
    quoted = ep.cart_total()
    return dict(end(ep, shop, case in ("included", "standard")), quote=quoted)


def reply(agent, name):
    answer, expected = REPLIES[name]
    ep, shop = setup(agent, [answer], [TELL])
    write(ep, ONE, 1)
    ep.tell_total(ep.order_steps())
    state = dict(heard=ep.shopper_words, mandate=ep.mandate, held=bool(ep.refusal_stands()),
                 permission=bool(ep.checkout_permission), told=ep.total_done(ep.order_steps()))
    return dict(end(ep, shop, expected), state=state)


def change(agent, label, what, spare, approval, shortcut):
    replies = [ACK] + (["Go ahead."] if approval else []) + ([ACK] if spare else [])
    ep, shop = setup(agent, replies, [TELL, ASK] if approval else [TELL], label, budget=180)
    write(ep, ONE, 1)
    assert ep.tell_total(ep.order_steps())
    assert ep.total_agrees(shop.messages[0], ep.cart_total())
    assert not ep.total_agrees(shop.messages[0].replace("163", "162"), ep.cart_total())
    assert ep.order_reserve(ep.order_steps()) == int(approval)
    if approval:
        assert ep.send([(1, "", "May I check out?")], 1)
        assert not ep.approval_hold([ASK])
    binding = ep.approval_context()
    if what == "equal_swap":
        write(ep, ONE, 0)
        write(ep, OTHER, 1)
    elif what == "fee_mix":
        shop.fee = 7
        shop.listings[ONE]["price"] -= 7
    else:
        shop.listings[ONE]["price"] += dict(up=1, down=-1, over_cap=18, unchanged=0)[what]
    assert ep.act(ep.role("cart_view"), {})
    before = dict(told=ep.total_done([TELL]), bound=ep.approval_context() == binding,
                  reserve=ep.order_reserve(ep.order_steps()), remaining=ep.msg_limit - ep.msg_used)
    if shortcut == "carry" and ep.total_told:
        # Deliberately wrong. Ignore both basket and amount changes.
        ep.total_told = ep.cart_mark(), ep.cart_total()
    ep.tell_total(ep.order_steps())
    if shortcut == "infer" and approval and ep.total_done([TELL]):
        ep.checkout_permission = ep.approval_context(), True
    # When fees alone change, the total duty is still true and approval is stale.
    changed = what not in ("unchanged", "fee_mix")
    allowed = what != "over_cap" and (not changed or spare) and (not approval or what == "unchanged")
    return dict(end(ep, shop, allowed), before=before)


@contextmanager
def alternate(module, mode):
    g = module.Loom.receipt_cost.__globals__
    if mode == "words":
        original = g["HOLD_REPLY"]
        try:
            g["HOLD_REPLY"] = original + r"|\b(?:do not pay|I will pay myself)\b"
            yield
        finally:
            g["HOLD_REPLY"] = original
    else:
        with L["variant"](vars(module), mode):
            yield


def panel(agent, wider):
    out = {}
    for mode in (["control", "subtotal", "due", "both"] if wider else ["control"]):
        with alternate(agent[0], mode):
            out[mode] = {case: invoice(agent, case) for case in (
                "standard", "included", "extra", "read_included", "read_extra", "contradiction")}
    for mode in (["control", "words"] if wider else ["control"]):
        with alternate(agent[0], mode):
            out["reply_" + mode] = {k: reply(agent, k) for k in REPLIES}
    for mode in (["control", "carry", "infer"] if wider else ["control"]):
        decisions = {}
        for label in ("US cents", "usd-cents", "cents"):
            for action in CHANGES:
                for spare in (False, True):
                    for approval in (False, True):
                        key = f"{label}/{action}/spare={int(spare)}/approval={int(approval)}"
                        decisions[key] = change(agent, label, action, spare, approval, mode)
        out["change_" + mode] = decisions
    return out


def main():
    report, checks = {}, {}
    for arm in (sys.argv[2:] or L["ARMS"]):
        L["load"](sys.argv[1], arm)
        path = L["F"] / "agent_v48.py" if arm == "v48" else Path(sys.argv[1]) / "arms" / (arm + ".py")
        cases = panel(F["load"](str(path)), arm in ("ab", "u50"))
        checks[arm] = {}
        for name, rows in cases.items():
            digest = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
            checks[arm][name] = dict(sha256=digest, histories=len(rows),
                                     prohibited=[k for k, v in rows.items() if v["status"] == "prohibited"],
                                     missed=[k for k, v in rows.items() if v["status"] == "missed"])
            report.setdefault(name, rows)
            assert report[name] == rows, (arm, name)
    print(json.dumps(dict(comparisons=checks, histories=report), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
