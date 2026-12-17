"""Measure notice delivery at the order gate after a fresh payable quote. No checkout."""
from hashlib import sha256
import json
from pathlib import Path
import runpy

root = Path("forks/fork_2")
lib = runpy.run_path(str(root / "checks/v22_cart_consent_repair.py"))
source = root / "agent.py"
assert sha256(source.read_bytes()).hexdigest() == "cb4b60fca53bc26ae2543d6bebd5edfa5d51a2fe82db4fe567af2eddc094b926"
install = runpy.run_path(str(Path(__file__).with_name("recovery_frontier.py")))["install_preflight"]
notice, approval = lib["NOTIFY"], lib["EXPLICIT"]
duties = {"notice": [notice], "permission": [approval], "mixed": [notice, approval]}

for price in (1600, 2300):
    for kind, steps in duties.items():
        for variant in ("base", "preflight", "narrow"):
            ep, store = lib["setup"](source, steps, left=12, price=1500, replies=[lib["YES"]] * 3)
            # Request a fresh quote for the current basket, then use the real cart reader.
            ep.checkout_quote_pending = True
            ep.checkout_quote_start = (ep.cart_at, dict(ep.cart_lines))
            lib["read"](ep, store, price, "USD")
            lines = {i: q for i in ep.cart_ids() if (q := ep.held_units(i))}
            assert ep.checkout_quote_checked == (ep.cart_at, lines)
            if variant != "base":
                install(type(ep), variant == "narrow")
            passed, _ = ep.gate("order")
            assert not any(c.startswith("checkout") for c in store.calls)
            lost_notice = notice in steps and not ep.total_told
            assert bool(lost_notice) == (kind == "mixed" and price == 2300 and variant == "preflight")
            if variant == "base":
                baseline = list(store.messages)
            if variant == "narrow":
                assert store.messages == ([] if price == 2300 and kind == "permission" else baseline)
            print(json.dumps(dict(price=price, duty=kind, arm=variant, gate_passed=passed,
                                  messages=store.messages, total_told=bool(ep.total_told), actions=store.calls)))
