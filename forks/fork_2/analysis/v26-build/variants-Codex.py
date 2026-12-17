"""Challenge ordering, price and inventory on copies of two agent states. No model or store service."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import random
import runpy
import sys
from types import SimpleNamespace


HERE = Path(__file__).resolve().parent
G = runpy.run_path(str(HERE / "guards-Codex.py"))
CASES = ("clean", "one affordable", "one available", "price change", "stock loss", "changed item",
         "truncated evidence", "reversed response", "missing price", "changed reply", "lower spending limit")


def experiment(module, captured, seed, case):
    base, number, name, key, initial, fits, reply, records = captured
    rnd = random.Random(seed)
    a = G["clone"](base)
    # Change parsed item order, independently change the order in which the shop listed the products.
    positions = list(a.items)
    item = a.items.pop(number-1)
    n = rnd.randint(1, len(a.items))
    a.items.insert(n-1, item)
    # Category bindings and individual spending limits refer to the parsed item numbers.
    a.adopted = {label: a.items.index(positions[old-1])+1 for label, old in a.adopted.items()}
    a.owners_seen.clear()
    limits = {}
    for (scope, unit), entry in a.spending_limits.items():
        if scope.startswith("item "):
            owner = positions[int(scope.split()[-1])-1]
            scope = f"item {a.items.index(owner)+1}"
            if case == "lower spending limit" and owner is item:
                entry = dict(entry, cap=0)
        limits[scope, unit] = dict(entry, scope=scope)
    a.spending_limits = limits
    assert a.unheld_items() == [n]
    ids = list(initial)
    rnd.shuffle(ids)
    rows = dict(zip(initial, deepcopy(records), strict=True))
    cap = int(a.price_cap(n))
    ids_set = set(ids)
    for ident in a.named_ids(n):
        if ident not in ids_set:
            a.rows[ident][a.stock_key] = False
    a.seen_order = ids + [i for i in a.seen_order if i not in ids_set]
    for ident in ids:
        price = rnd.randint(1, cap)
        a.rows[ident][a.price_key] = rows[ident][a.price_key] = price
    if case == "one affordable":
        for ident in ids[1:]:
            a.rows[ident][a.price_key] = cap+1
    elif case == "one available":
        for ident in ids[1:]:
            a.rows[ident][a.stock_key] = False
    before = (a.held_cart(), a.calls, a.msg_used, a.cost, a.buys, deepcopy(a.full))
    dispatches = []

    def store(route, payload):
        assert route == "/environment/call" and not dispatches
        assert payload["action"] == dict(name=name, args={key: ids}), payload["action"]
        dispatches.append(payload["action"])
        observed = [rows[i] for i in ids]
        if case == "price change":
            observed[-1][a.price_key] += 1
        elif case == "stock loss":
            observed[-1][a.stock_key] = False
        elif case == "changed item":
            a.items[n-1], a.items[-1] = a.items[-1], a.items[n-1]
        elif case == "truncated evidence":
            observed.pop()
        elif case == "reversed response":
            observed.reverse()
        elif case == "missing price":
            del observed[0][a.price_key]
        elif case == "changed reply":
            a.shopper_words[-1] = "I have one more condition."
        return SimpleNamespace(data=dict(reply, observation={"results": observed}), error=None)

    module._env = SimpleNamespace(post_verbose=store)
    note = a.compare_gap()
    assert len(dispatches) == int(case not in {"one affordable", "one available"}), (seed, case, note)
    assert bool(note) == (case == "clean"), (seed, case, note, a.trace[-1:])
    if note:
        first = next(i for i in ids if i in fits)
        assert f"Item {n} " in note and first in note and str(a.price_of(first)) in note
    assert not any(e["kind"] == "soft_crash" for e in a.trace)
    assert before == (a.held_cart(), a.calls, a.msg_used, a.cost, a.buys, a.full)
    return n, len(dispatches), int(bool(note))


def main(source, paid):
    pin = sha256(source.read_bytes()).hexdigest()
    seeds = [int(pin[:12], 16)+k for k in range(12)]
    summary = []
    for info in G["STATES"]:
        mod, captured = G["capture"](source, paid, info)
        trials = [experiment(mod, captured, seed, case) for seed in seeds for case in CASES]
        summary.append(dict(cell=info[0], trials=len(trials), positions=sorted({n for n, _, _ in trials}),
                            comparisons=sum(count for _, count, _ in trials), notes=sum(n for _, _, n in trials)))
    return dict(source=pin, synthetic_state_seeds=seeds, cases=CASES, states=summary,
                trials=sum(s["trials"] for s in summary))


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()), indent=2))
