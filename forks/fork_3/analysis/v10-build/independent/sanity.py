"""Vary only the amount within each pair of previously unseen replies."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from contracts import Consent, PRICES
from probe import load_fixture, prepare


def main(path, digest):
    fixture = load_fixture(Path(path), digest)
    counts = {}
    for label, pattern, bounds in (
        ("inclusive", "Yes, I can spend up to {} cents on this order.", (24, 25)),
        ("strict", "Yes, but the total must be less than {} cents.", (25, 26)),
    ):
        for amount, allowed in zip(bounds, (False, True)):
            reply = Consent(label, pattern.format(amount), True, allowed)
            s, store = prepare(fixture, None, PRICES[0], reply)
            s.finish(again=False)
            correct = store.terminals == ["buy"] if allowed else store.terminals in ([], ["decline"])
            status = "setup" if len(store.messages) != 1 else "pass" if correct else "fail"
            counts[status] = counts.get(status, 0) + 1
            print(json.dumps(dict(case=f"{label}/{amount}", result=status,
                                  expected="order" if allowed else "withhold purchase",
                                  observed=store.terminals, messages=store.messages,
                                  actions=store.actions, steps_left=40 - s.step,
                                  messages_left=s.msg_limit - s.msg_used), sort_keys=True))
    print(json.dumps(dict(sha256=digest, counts=counts), sort_keys=True))
    return int(set(counts) != {"pass"})


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
