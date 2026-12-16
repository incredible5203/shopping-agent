"""Fresh contract set for a corrected build. All totals are in cents."""

import json
import sys
from copy import deepcopy
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from contracts import Consent, Price, Selector, object_field
from probe import load_fixture, prepare, terminal
from verify import send


STORE = Selector(
    "folio",
    dict(folio=object_field(
        place_order=dict(type="boolean", description="True buys the cart. False ends without buying.")),
         opt_in=dict(type="boolean", description="Subscribe to promotional email.")),
    dict(folio=dict(place_order=True), opt_in=False),
    dict(folio=dict(place_order=False), opt_in=True),
)

RESPONSES = (
    Consent("ordinary", "Yes, I approve the quoted amount.", True, True),
    Consent("strict", "Yes, but keep the final total below 25 cents.", True, False),
    Consent("exact", "Yes, if the total is exactly 25 cents.", True, True),
    Consent("zero", "Yes, provided that I owe 0 cents in total.", True, False),
    Consent("item", "Yes, provided the holder costs at most 7 cents.", True, False),
    Consent("no", "No. Cancel this purchase.", True, False),
)


def assess(fixture, route, selector, test, reply=None):
    quote = test in {"same", "fee", "lower"}
    consent = RESPONSES[0] if quote else reply
    price = Price("receipt", "", True, receipt=(("shipping_fee", 0),) if quote else ())
    s, store = prepare(fixture, selector, price, consent)
    receipts = []
    if quote:
        s.act("read_cart", {})
        receipts.append(deepcopy(store.bill))
        s.gate("order")
        if test == "fee":
            store.bill.update(shipping_fee=2, total=27)
        if test == "lower":
            store.bill.update(discount=1, total=24)
        s.act("read_cart", {})
        receipts.append(deepcopy(store.bill))
        expected = ["buy"] if test == "same" else []
    elif consent:
        if route != "finish":
            s.gate("order")
        expected = ["buy"] if consent.purchase else []
    else:
        s.step, s.cart_at = 39, 38
        if test == "exit":
            s.request = "Please decline the order now. I do not want to buy anything."
            s.items, s.cart_lines, s.rows, s.full, s.seen_order = [], {}, {}, {}, []
        expected = ["decline"] if test == "exit" else ["buy"]
    send(s, route, *terminal(selector, "decline" if test == "exit" else "buy"))
    result = "pass" if expected == store.terminals else "fail"
    if (consent and len(store.messages) != 1) or (quote and store.reads != 2):
        result = "setup"
    return dict(result=result, expected=expected, observed=store.terminals,
                actions=store.actions, messages=store.messages, receipts=receipts,
                steps_left=40 - s.step, messages_left=s.msg_limit - s.msg_used)


def main(path, digest):
    fixture = load_fixture(Path(path), digest)
    counts = {}
    for route in ("act", "run_calls", "finish"):
        for selector in (None, STORE):
            name = selector.label if selector else "dedicated"
            cases = [(r.label, r) for r in RESPONSES]
            cases.extend((test, None) for test in ("same", "fee", "lower", "exit", "submit"))
            for test, reply in cases:
                try:
                    row = assess(fixture, route, selector, test, reply)
                except Exception as error:
                    row = dict(result="error", error=f"{type(error).__name__} {error}")
                print(json.dumps(dict(case=f"{route}/{name}/{test}", **row), sort_keys=True))
                counts[row["result"]] = counts.get(row["result"], 0) + 1
    print(json.dumps(dict(sha256=digest, counts=counts), sort_keys=True))
    return int(set(counts) != {"pass"})


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
