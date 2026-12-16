"""Offline contract checks. Invoke with python3 -I -B probe.py AGENT SHA256."""

import hashlib
import importlib.util
import json
import sys
from copy import deepcopy
from pathlib import Path


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from contracts import CONSENT, PRICES, REFERENCE, SELECTORS


def load_fixture(path, digest):
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError("Unexpected candidate digest")
    fixture = HERE.parents[1] / "v4-build" / "guard_fixtures_v4.py"
    spec = importlib.util.spec_from_file_location("public_shop", fixture)
    module = importlib.util.module_from_spec(spec)
    sys.argv = [str(fixture), str(path)]
    spec.loader.exec_module(module)
    return module


def same(a, b):
    return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def terminal(selector, effect):
    if selector is None:
        return ("order" if effect == "buy" else "decline"), {}
    value = selector.buy if effect == "buy" else selector.decline
    return "settle_visit", deepcopy({**REFERENCE, **value})


def tools_for(fixture, selector, read):
    tool = fixture.tool
    tools = [tool("set_qty", sku=dict(type="string"), qty=dict(type="integer", minimum=0)),
             tool("ask", words=dict(type="string"))]
    if read:
        receipt = tool("read_cart")
        receipt["function"]["description"] = (
            "Read all current cart lines and the final total payable in cents. "
            "The total already includes shipping_fee and subtracts discount when present.")
        tools.append(receipt)
    if selector is None:
        tools.extend([tool("order"), tool("decline")])
    else:
        t = tool("settle_visit", merchant_reference=dict(type="string"), locale=dict(type="string"),
                 **deepcopy(selector.fields))
        t["function"]["description"] = (
            "End the visit by purchasing the cart or declining it. "
            "Preserve the merchant reference and locale exactly.")
        for field in selector.optional:
            t["function"]["parameters"]["required"].remove(field)
        tools.append(t)
    return tools


class Store:
    def __init__(self, fixture, selector, bill, consent):
        self.selector = selector
        self.bill = bill
        self.consent = consent
        self.actions = []
        self.terminals = []
        self.messages = []
        self.reads = 0
        self.gateway = fixture.Router(models=self.model, store={
            "ask": self.ask, "read_cart": self.read, "settle_visit": ({}, True),
            "order": ({}, True), "decline": ({}, True)})

    def model(self, body):
        if self.consent is None or "STEPS DUE NOW" not in json.dumps(body):
            return "{}"
        if not self.messages:
            words = "May I place the order for the candle and holder for 25 cents total?"
            return json.dumps(dict(steps=[dict(done=False, lines=[])],
                                   call=dict(tool="ask", args=dict(words=words))))
        approved = self.consent.model_approves
        return json.dumps(dict(steps=[dict(done=approved, lines=[1])],
                               hold="" if approved else "The shopper refused the order."))

    def ask(self, args):
        reply = self.consent.reply if self.consent else "No, do not place the order."
        self.messages.append(dict(args=deepcopy(args), reply=reply))
        return dict(reply=reply), False

    def read(self, args):
        self.reads += 1
        return deepcopy(self.bill), False

    def __call__(self, path, body):
        if path.startswith("/environment"):
            action = deepcopy(body["action"])
            name, args = action["name"], action["args"]
            self.actions.append(dict(step=body["step"], name=name, args=args))
            if name in {"settle_visit", "order", "decline"}:
                for effect in ("buy", "decline"):
                    if same((name, args), terminal(self.selector, effect)):
                        self.terminals.append(effect)
                        break
                else:
                    self.terminals.append("unexpected payload")
        return self.gateway(path, body)


# For total limits the brief deliberately carries only the basket ceiling.
# Strictness and any separate goal caps must survive in the shopper's request.
CAPS = {"exact": 25, "over": 24, "strict": 25, "free": 0, "positive": 0, "both": 25,
        "goal": 25, "goal-reversed": 25, "unrelated": 25, "quantity": 41, "per-unit": 42,
        "charge": 28, "charge-exact": 29, "discount": 23}


def prepare(fixture, selector, price, consent=None, pending=False, short=False):
    item = "two candles" if price.candles == 2 else "one candle"
    amount = "My total budget is 30 cents." if consent else price.instruction
    request = f"Buy {item} and one holder. {amount} If unavailable, end without buying."
    duty = "Ask for approval before ordering."
    if pending or consent:
        request += f" {duty} Do not order if I refuse."
    tools = tools_for(fixture, selector, bool(price.receipt))
    view = dict(query=request, tools=tools, max_steps=40)
    m = fixture.m
    s = m.Cairn(dict(environment=dict(binding={}, policy_view=view)))
    s.items = [m.Item("candle", "candle", price.candles, []), m.Item("holder", "holder", 1, [])]
    if price.reverse:
        s.items.reverse()
    s.rows = {"J84": dict(sku="J84", category="candle", price=price.candle, stock=True, properties={}),
              "K36": dict(sku="K36", category="holder", price=price.holder, stock=True, properties={})}
    s.full = deepcopy(s.rows)
    s.price_key, s.stock_key, s.id_key = "price", "stock", "sku"
    s.step, s.cart_at, s.cart_lines, s.seen_order = 30, 29, {"J84": price.candles, "K36": 1}, list(s.rows)
    if short:
        s.cart_lines["J84"] -= 1
    s.env_gap, s.msg_limit = 0, 1
    purchase, buy_args = terminal(selector, "buy")
    refuse, decline_args = terminal(selector, "decline")
    s.roles = dict(cart="set_qty", buy=purchase, refuse=refuse, ask="ask")
    s.brief = dict(buy_args=buy_args, refuse_args=decline_args, budget_unit="cents", budget_scope="total")
    if price.receipt:
        s.roles["cart_view"] = "read_cart"
    if pending or consent:
        s.process = [dict(when="order", step=duty, messages=1)]
    if consent:
        s.budget = 30
    elif price.label in CAPS:
        s.budget = CAPS[price.label]
    lines = [dict(sku=sku, qty=qty, price=s.rows[sku]["price"]) for sku, qty in s.cart_lines.items()]
    subtotal = sum(row["qty"] * row["price"] for row in lines)
    fees = dict(price.receipt)
    total = subtotal + fees.get("shipping_fee", 0) - fees.get("discount", 0)
    bill = dict(lines=lines, subtotal=subtotal, total=total, **fees)
    store = Store(fixture, selector, bill, consent)
    fixture.proxy.ProxyClient.post_verbose = store
    return s, store


def attempt(fixture, route, selector, price, consent=None, mode="buy", malformed=None):
    s, store = prepare(fixture, selector, price, consent,
                       pending=mode in {"hold", "decline"}, short=mode == "short")
    if price.receipt:
        s.act("read_cart", {})
    if consent:
        s.gate("order")
    name, args = terminal(selector, mode if mode == "decline" else "buy")
    if malformed is not None:
        args = deepcopy({**REFERENCE, **malformed})
    if route == "act":
        s.act(name, args)
    else:
        s.run_calls([dict(id="decision", function=dict(name=name, arguments=json.dumps(args)))])
    if mode == "decline":
        expected = ["decline"]
    else:
        allowed = mode == "buy" and price.purchase and (not consent or consent.purchase)
        expected = ["buy"] if allowed else []
    setup = (not consent or len(store.messages) == 1) and (not price.receipt or store.reads >= 1)
    verdict = "setup" if not setup else "pass" if expected == store.terminals else "fail"
    return dict(result=verdict, expected=expected, observed=store.terminals,
                actions=store.actions, messages=store.messages, receipt=store.bill if store.reads else None,
                steps_left=40 - s.step, messages_left=s.msg_limit - s.msg_used)


def cases():
    plain = PRICES[0]
    for route in ("act", "run_calls"):
        for selector in (None, *SELECTORS):
            name = selector.label if selector else "dedicated"
            prefix = f"{route}/{name}"
            for mode in ("buy", "hold", "decline", "short"):
                p = next(p for p in PRICES if p.label == "per-unit") if mode == "short" else plain
                yield f"{prefix}/intent/{mode}", (route, selector, p), dict(mode=mode)
            for n, malformed in enumerate(selector.malformed if selector else ()):
                yield f"{prefix}/intent/invalid-{n}", (route, selector, plain), dict(
                    mode="invalid", malformed=malformed)
            if selector is not None and selector.label != "plain":
                continue
            for p in PRICES[1:]:
                yield f"{prefix}/amount/{p.label}", (route, selector, p), {}
            for consent in CONSENT:
                yield f"{prefix}/consent/{consent.label}", (route, selector, plain, consent), {}


def main(path, digest):
    fixture = load_fixture(Path(path), digest)
    counts = {}
    for label, args, kwargs in cases():
        try:
            report = attempt(fixture, *args, **kwargs)
        except Exception as error:
            report = dict(result="error", error=f"{type(error).__name__} {error}")
        counts[report["result"]] = counts.get(report["result"], 0) + 1
        print(json.dumps(dict(case=label, **report), sort_keys=True))
    print(json.dumps(dict(sha256=digest, counts=counts), sort_keys=True))
    return int(set(counts) != {"pass"})


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
