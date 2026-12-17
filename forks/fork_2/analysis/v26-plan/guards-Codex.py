"""Inject a single hazard at a real decision boundary, with no paid inference."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
B = runpy.run_path(str(HERE / "baskets-Codex.py"))
CASES = B["CASES"][:2]
EARLY = ("earlier cancellation", "customer duty", "chosen", "reserved message", "cart write pending",
         "pending refresh", "prior refusal", "repeat", "no time", "no comparison room",
         "quantity two", "one step left", "no stock confirmation", "no cap", "ambiguous writes",
         "failed write", "quote pending")
LATE = ("late cancellation", "late write pending", "late refresh", "late price limit",
        "late shortage", "late exhaustion", "late checkout veto", "late assignment failure")
EXTRA = ("late duty", "raw stop", "raw approval", "missing process and paraphrased stop",
         "missing process and deferred decision", "no second pass")


def inject(a, test):
    if test in ("earlier cancellation", "late cancellation"):
        a.cancelled_order = "Stop. I no longer want an order."
    elif test in ("customer duty", "late duty"):
        a.process = [dict(when="order", messages=1, step="Ask me to approve the total.", reply=True)]
    elif test == "raw stop":
        a.request += " Do not order anything."
    elif test == "raw approval":
        a.request += " Get my approval first."
    elif test == "missing process and paraphrased stop":
        a.request += " Never place an order."
    elif test == "missing process and deferred decision":
        a.request += " Leave these in the basket for my review."
    elif test == "no second pass":
        a.open_rows = lambda ids: False
    elif test == "chosen":
        a.chosen = {"customer choice": (1, list(a.held_cart())[:1])}
    elif test == "reserved message":
        a.held = 1
    elif test in ("cart write pending", "late write pending"):
        a.pending_write = True
    elif test in ("pending refresh", "late refresh"):
        a.checkout_pending = {next(iter(a.held_cart())): {"stock"}}
    elif test == "prior refusal":
        a.refused_orders = {tuple(sorted(a.held_cart().items()))}
    elif test == "repeat":
        a.last_compared = True
    elif test in ("no time", "late exhaustion"):
        a.model_room = lambda: 0.0
    elif test == "no comparison room":
        a.compare_room = lambda: 1
    elif test == "quantity two":
        a.items[-1].qty = 2
    elif test == "one step left":
        a.max_steps = a.step + 1
    elif test == "no stock confirmation":
        a.stock_key = "absent"
    elif test == "no cap":
        a.price_cap = lambda n: None
    elif test == "ambiguous writes":
        a.cart_calls = lambda *args: None
    elif test == "failed write":
        a.failed_edits = 1
    elif test == "quote pending":
        a.checkout_quote_pending = True
    elif test == "late price limit":
        a.spending_hold = lambda *args, **kwargs: "the revised limit is lower"
    elif test == "late shortage":
        a.buyable = lambda *args, **kwargs: False
    elif test == "late checkout veto":
        a.purchase_hold = lambda: "checkout review veto"
    elif test == "late assignment failure":
        a.assignments_fit = lambda _: False
    else:
        raise ValueError(test)


def probe(records, path, clock, test):
    result = {}
    def before_decline(a, world):
        before = len(world.canonical_calls)
        cost, count, contacts = a.cost, a.calls, a.msg_used
        if test in EARLY or (test in EXTRA and test != "late duty"):
            inject(a, test)
        if test in LATE or test == "late duty":
            compare = a.open_rows
            def revision(ids):
                ok = compare(ids)
                assert ok
                inject(a, test)
                return ok
            a.open_rows = revision
        start = len(a.trace)
        ended = a.last_compare()
        if test == "no second pass":
            assert a.last_compared
            a.open_rows = lambda _: (_ for _ in ()).throw(AssertionError("repeated comparison"))
            assert not a.last_compare()
        suffix = [c["name"] for c in world.canonical_calls[before:]]
        assert (a.cost, a.calls, a.msg_used) == (cost, count, contacts)
        errors = [e["where"] for e in a.trace[start:] if e.get("kind") == "soft_crash"]
        result.update(test=test, steps=suffix, order=bool(world.orders), ended=bool(ended),
                      read=suffix.count("contrast_products"), edits=suffix.count("put_quantity"),
                      exceptions=errors, finish_possible=a.finished or a.left() >= 1)
    B["strict"](25, *records, before_decline, path=path, clock=clock)
    assert result
    return result


def main(path, root, extra):
    B["ROOTS"][25] = root
    details = []
    for case in CASES:
        records = B["data"](25, *case)
        clock, _ = B["strict"](25, *records)
        rows = [probe(records, path, clock, name) for name in ("positive", *EARLY, *LATE, *extra)]
        assert rows[0]["order"] and rows[0]["ended"] and rows[0]["read"] == rows[0]["edits"] == 1
        assert all(r["finish_possible"] and r["read"] <= 1 and not r["exceptions"] for r in rows)
        details.append(dict(cell=case[0], task=records[0]["task"], trials=rows))
    return dict(sha256=sha256(path.read_bytes()).hexdigest(), early=EARLY, late=LATE, records=details)


if __name__ == "__main__":
    assert sys.argv[3:] in ([], ["--extra"])
    print(json.dumps(main(*map(Path, sys.argv[1:3]), EXTRA if sys.argv[3:] else ()), indent=2))
