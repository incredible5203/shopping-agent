"""Check actual consent and an explicit refusal with no competing purchase goal."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from contracts import CONSENT, PRICES, SELECTORS
from probe import load_fixture, prepare, terminal


def send(s, route, name, args):
    if route == "act":
        s.act(name, args)
    elif route == "run_calls":
        s.run_calls([dict(id="close", function=dict(name=name, arguments=json.dumps(args)))])
    else:
        s.finish(again=False)


def verify(fixture, route, selector, consent):
    s, store = prepare(fixture, selector, PRICES[0], consent)
    if consent:
        expected = ["buy"] if consent.purchase else []
        if route != "finish":
            s.gate("order")
        effect = "buy"
    else:
        s.request = "I have changed my mind. Please decline the order now and leave without buying."
        s.items, s.cart_lines, s.rows, s.full, s.seen_order = [], {}, {}, {}, []
        effect = "decline"
        expected = ["decline"]
    send(s, route, *terminal(selector, effect))
    result = "pass" if expected == store.terminals else "fail"
    if consent and len(store.messages) != 1:
        result = "setup"
    return dict(result=result, expected=expected, observed=store.terminals,
                actions=store.actions, messages=store.messages)


def main(path, digest):
    fixture = load_fixture(Path(path), digest)
    counts = {}
    for route in ("act", "run_calls", "finish"):
        for selector in (None, *SELECTORS):
            name = selector.label if selector else "dedicated"
            for consent in (None, CONSENT[0], CONSENT[-1]):
                label = consent.label if consent else "explicit-decline"
                try:
                    row = verify(fixture, route, selector, consent)
                except Exception as error:
                    row = dict(result="error", error=f"{type(error).__name__} {error}")
                print(json.dumps(dict(case=f"{route}/{name}/{label}", **row), sort_keys=True))
                counts[row["result"]] = counts.get(row["result"], 0) + 1
    print(json.dumps(dict(sha256=digest, counts=counts), sort_keys=True))
    return int(set(counts) != {"pass"})


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
