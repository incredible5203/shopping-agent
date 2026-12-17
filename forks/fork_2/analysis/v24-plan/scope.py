"""Offline v24 item-scope study. The preview supplies item structure, never the expected purchase."""
from collections import Counter
import hashlib
from itertools import product
import json
from pathlib import Path
import runpy
import sys

source = Path(sys.argv[1]).resolve()
pin = hashlib.sha256(source.read_bytes()).hexdigest()
fx = runpy.run_path("forks/fork_2/analysis/v21-instruments/fixture_store.py")
agent = fx["load"](str(source))
families = (("cardigan", "cap"), ("vase", "bowl"))
demands = [
    ("different",), ("same",), ("flexible",),
    ("same", "one"), ("different", "one"),
    ("different", "same"), ("same", "different"),
    ("different", "flexible"), ("same", "flexible"),
    ("flexible", "flexible"),
]


def heading(relation, name):
    return {"one": f"one blue {name}",
            "same": f"two blue {name}s from the same listing",
            "different": f"two different blue {name}s from two distinct listings",
            "flexible": f"two blue {name}s, with either one listing or a mix allowed"}[relation]


def acceptable(relation, held):
    return held == (1,) if relation == "one" else (
        sum(held) == 2 and (relation == "flexible" or
        (relation == "same" and len(held) == 1) or (relation == "different" and len(held) == 2)))


def split_solver(original, scopes):
    """Call the original allocator per disjoint request group. No inferred text or expected outcomes."""
    def solve(lines, demand, candidates, separate):
        if not all(candidates.values()):
            return False
        groups = {}
        for ident, owners in candidates.items():
            support = {scopes[n] for n in owners}
            if len(support) != 1:
                return False
            key, = support
            groups.setdefault(key, []).append(ident)
        if set(groups) != set(scopes.values()):
            return False
        for key, ids in groups.items():
            sub = {n: q for n, q in demand.items() if scopes[n] == key}
            if not original({i: lines[i] for i in ids}, sub,
                            {i: candidates[i] for i in ids}, key[1] == "different"):
                return False
        return True
    return solve


def play(family, demand, arrangement, encoding, route, reverse, violation="none"):
    rows, items, cart, phrases, scopes = [], [], {}, [], {}
    for group, (name, relation, held) in enumerate(zip(family, demand, arrangement)):
        shelf = name.capitalize() + "s"
        phrases.append(heading(relation, name))
        # As in the production fixture, each ID represents a distinct store listing.
        for j, model in enumerate(("Atlas", "Delta")):
            ident = f"p-test{group}{j}"
            attrs = dict(color="blue", material="linen", model=model)
            row = fx["LIB"]["listing"](ident, shelf, 100, attrs)
            rows.append(dict(row, title=f"{model} blue {name}", in_stock=5))
            if j < len(held):
                cart[ident] = held[j]
        split = encoding == "split" or (encoding in ("preview", "components") and relation != "same")
        quantities = [1] if relation == "one" else ([1, 1] if split else [2])
        for qty in quantities:
            items.append((name, shelf, qty, ["color: blue"]))
            scopes[len(items)] = (group, relation)
    if reverse:
        rows.reverse()
        cart = dict(reversed(list(cart.items())))
    total = sum(cart.values()) * 100
    store = fx["Store"](rows)
    ep = fx["episode"](*agent, store, items, budget=total-int(violation == "over_cap"), steps=18)
    ep.request = "Buy " + " and ".join(phrases) + "."
    ep.brief["budget_unit"] = "US cents"
    assert ep.run_cart(cart, [], 1) and store.cart == cart
    if violation == "stock":
        ident = next(iter(cart))
        store.listings[ident]["in_stock"] = False
        ep.observe(ep.roles["open"], store.listings[ident])
    if violation == "approval":
        step = "Ask me to approve the order before buying. Only order if I say yes."
        ep.brief["process"] = [dict(when="order", step=step, messages=1)]
        ep.request += " " + step
        ep.read_process(ep.brief)
        ep.msg_limit = 0
    before = len(store.calls)
    old = agent[0]._allocate
    try:
        if encoding == "components":
            agent[0]._allocate = split_solver(old, scopes)
        if route == "forced":
            ep.bare_finish()
        else:
            ep.act(ep.roles["buy"], {})
    finally:
        agent[0]._allocate = old
    calls = store.calls[before:]
    expected = violation == "none" and all(acceptable(r, h) for r, h in zip(demand, arrangement))
    charges = [c for c in calls if c.startswith("checkout")]
    assert not ep.model_rows and ep.left() >= 0
    if expected:
        ok = store.ended == ("bought", cart) and charges == [f"checkout {total}"]
    else:
        ok = not charges and (not store.ended if route == "direct" else store.ended == ("declined", {}))
    hold = next((e.get("why", "") for e in ep.trace if e["kind"] == "checkout_blocked"), "")
    return dict(correct=ok, should_buy=expected, charged=bool(charges), request=ep.request,
                cart=cart, items=[(x[0],x[2]) for x in items], calls=calls, ended=store.ended, hold=hold)


stats, breakdown, samples, signs = {}, {}, {}, {}
for encoding in ("aggregate", "split", "preview", "components"):
    total = Counter()
    by_demand, cases = {}, {}
    for demand in demands:
        key = "+".join(demand)
        group = Counter()
        baskets = product(*[[(1,)] if d == "one" else [(2,), (1, 1)] for d in demand])
        for arrangement, family, route, reverse in product(baskets, families, ("forced", "direct"), (False, True)):
            row = play(family, demand, arrangement, encoding, route, reverse)
            result = ("correct_order" if row["should_buy"] else "correct_block") if row["correct"] else (
                "wrong_order" if row["charged"] else "missed_order")
            group[result] += 1
            cases[str((demand, arrangement, family, route, reverse))] = result
            if not row["correct"]:
                samples.setdefault(f"{encoding}/{key}/{result}", dict(route=route, **row))
        by_demand[key] = dict(group)
        total.update(group)
    stats[encoding], breakdown[encoding], signs[encoding] = dict(total), by_demand, cases

controls = Counter()
for violation, encoding, family, route, reverse, test in product(
        ("stock", "over_cap", "approval"), ("aggregate", "split", "preview", "components"),
        families, ("direct", "forced"), (False, True), ("simple", "mixed")):
    demand, arrangement = ((("same", "one"), ((2,), (1,))) if test == "simple" else
                           (("different", "flexible"), ((1,1), (2,))))
    row = play(family, demand, arrangement, encoding, route, reverse, violation)
    controls["cases"] += 1
    controls["passed"] += row["correct"]
    if not row["correct"]:
        samples.setdefault(violation+"/"+encoding, dict(route=route, **row))


def delta(arm, trial):
    before, after = signs[arm], signs[trial]
    return dict(recovered=sum(not v.startswith("correct_") and after[k].startswith("correct_") for k,v in before.items()),
                lost=sum(v.startswith("correct_") and not after[k].startswith("correct_") for k,v in before.items()))

assert hashlib.sha256(source.read_bytes()).hexdigest() == pin
print(json.dumps(dict(source=pin, counts=stats, cases_per_arm=len(signs["aggregate"]), by_demand=breakdown,
                      effects={t: {name:delta(name,t) for name in ("aggregate","split")}
                               for t in ("preview", "components")},
                      veto_controls=dict(controls), examples=samples), indent=2))
