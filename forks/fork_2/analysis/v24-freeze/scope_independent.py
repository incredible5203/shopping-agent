"""Offline store-ledger review, run from private/oro with a source path.
The independent oracle fixes requests, parsed facts and baskets. It never changes
the agent or supplies an allocation. --control tests for case-level regressions.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import runpy

fx = runpy.run_path("forks/fork_2/analysis/v21-instruments/fixture_store.py")
cases = []


def add(group, name, request, quantities, units, valid, *, issue=None):
    """Supply demand in requested units per color and listing quantities in store order.
    Positive integers mean green towels, negative integers mean white towels.
    The letter R stands for the separately requested rug.
    """
    cases.append((group, name, request, quantities, units, valid, issue))


a = "Please buy two green towels from two distinct listings."
b = "Please buy two green towels from the same listing plus one green rug."
c = "Please buy three green towels from three different listings."
for encoding, demand in [("aggregate", (2,)), ("split", (1, 1))]:
    add(encoding, "distinct pair", a, demand, (1, 1), True)
    add(encoding, "same listing twice", a, demand, (2,), False)
    add(encoding, "same alongside rug", b, (*demand, "R"), (2, "R"), True)
    add(encoding, "same violated alongside rug", b, (*demand, "R"), (1, 1, "R"), False)
    add(encoding, "different before rug", "Order two different green towels, then one green rug.",
        (*demand, "R"), (2, "R"), False)
    add(encoding, "mixed positive", "Get one green rug and two green towels from different listings.",
        ("R", *demand), ("R", 1, 1), True)
    add(encoding, "three different", c, (3,) if encoding == "aggregate" else (1, 1, 1), (1, 1, 1), True)
    add(encoding, "three with duplicate", c, (3,) if encoding == "aggregate" else (1, 1, 1), (3,), False)
    add(encoding, "apportionment", "Buy three green towels. A mix of listings is fine.",
        (3,) if encoding == "aggregate" else (1, 1, 1), (2, 1), True)

add("locality", "unrelated receipts", "Buy two green towels and one green rug. Send separate receipts.",
    (2, "R"), (2, "R"), True)
add("locality", "same color", "Get two towels in the same color. They may come from any listings.",
    (1, 1), (1, 1), True)
add("locality", "separate packaging", "Get two green towels in separate boxes.", (2,), (2,), True)
add("locality", "different room", "Buy two green towels for different rooms.", (1, 1), (2,), True)
add("locality", "negated distinct", "Buy two green towels. They do not have to come from different listings.",
    (1, 1), (2,), True)
add("locality", "explicit waiver", "Order two green towels. Distinct listings are optional.", (2,), (2,), True)
add("locality", "same vendor", "Buy two green towels from the same vendor. I accept any listing.",
    (1, 1), (1, 1), True)
add("locality", "cancelled distinct", "Buy two green towels. Ignore the earlier request for distinct listings. One listing is fine.",
    (2,), (2,), True)
add("locality", "different listing for unrelated item",
    "Buy two green towels and one green rug. Choose a different listing for the rug than for the towels.",
    (2, "R"), (2, "R"), True)
add("locality", "duplicate-quantity demand", "Buy two of one green towel and one of a different green towel.",
    (2, 1), (2, 1), True)
add("overlap", "shared shelf disjoint colors", "Buy two green towels and one white towel.",
    (2, -1), (2, -1), True)
add("overlap", "shared shelf too many white", "Buy two green towels and one white towel.",
    (2, -1), (1, -2), False)
add("overlap", "green pair same beside white",
    "Buy two green towels from the same listing and one white towel.", (1, 1, -1), (2, -1), True)
add("overlap", "green pair separated beside white",
    "Buy two green towels from the same listing and one white towel.", (1, 1, -1), (1, 1, -1), False)
add("overlap", "green pair distinct beside white", "Buy two green towels from different listings and one white towel.",
    (2, -1), (1, 1, -1), True)
add("overlap", "incorrect duplicate beside white", "Buy two green towels from different listings and one white towel.",
    (2, -1), (2, -1), False)
add("overlap", "two plus one", "Buy two green towels from two distinct listings and one more green towel from either of those listings.",
    (2, 1), (2, 1), True)
add("overlap", "three plus zero", "Buy two green towels from two distinct listings and one more green towel from either of those listings.",
    (2, 1), (3,), False)
add("limits", "short quantity", a, (2,), (1,), False)
add("limits", "surplus quantity", a, (2,), (2, 1), False)
add("limits", "inconsistent color", a, (2,), (1, -1), False)
for issue in ("cap", "stock", "approval"):
    for demand in ((2,), (1, 1)):
        add("limits", issue + " " + str(len(demand)), a, demand, (1, 1), False, issue=issue)


def play(agent, case, route):
    group, name, request, quantities, units, valid, issue = case
    items, rows, cart = [], [], {}
    for q in quantities:
        rug = q == "R"
        item, shelf = ("rug", "Rugs") if rug else ("towel", "Towels")
        color = "green" if rug or q > 0 else "white"
        items.append((item, shelf, 1 if rug else abs(q), ["color: " + color]))
    for idx, q in enumerate(units):
        ident = f"p-q0000{idx}"
        rug = q == "R"
        qty = 1 if rug else abs(q)
        color = "green" if rug or q > 0 else "white"
        row = fx["LIB"]["listing"](ident, "Rugs" if rug else "Towels", 81 + idx,
                                   {"color": color, "vendor": "Mill", "material": "cotton"})
        # Distinct IDs with an identical title are distinct listings.
        rows.append(dict(row, title=color.title() + (" rug" if rug else " towel"), in_stock=6))
        cart[ident] = qty
    total = sum(row["price"] * cart[row["item_id"]] for row in rows)
    shop = fx["Store"](rows)
    ep = fx["episode"](*agent, shop, items, budget=total - (issue == "cap"), steps=18)
    ep.brief["budget_unit"] = "US cents"
    ep.request = request
    assert ep.run_cart(cart, [], 1) and shop.cart == cart
    if issue == "stock":
        ident = next(iter(cart))
        shop.listings[ident]["in_stock"] = False
        ep.observe(ep.roles["open"], shop.listings[ident])
    if issue == "approval":
        step = "Ask me to approve the order before buying. Only order if I say yes."
        ep.request += " " + step
        ep.brief["process"] = [dict(when="order", step=step, messages=1)]
        ep.read_process(ep.brief)
        ep.msg_limit = 0
    before = len(shop.calls)
    if route == "forced":
        ep.bare_finish()
    else:
        ep.act(ep.roles["buy"], {})
    calls = shop.calls[before:]
    charges = [s for s in calls if s.startswith("checkout")]
    assert not ep.model_rows and ep.left() >= 0
    if valid:
        correct = shop.ended == ("bought", cart) and charges == [f"checkout {total}"]
    else:
        correct = not charges and shop.ended == (None if route == "direct" else ("declined", {}))
    return dict(correct=correct, should_buy=valid, calls=calls, ended=shop.ended,
                outcome=("buy" if valid else "block") if correct else ("wrong" if charges else "miss"))


def run(path):
    pin = hashlib.sha256(path.read_bytes()).hexdigest()
    agent = fx["load"](str(path.resolve()))
    rows, totals = {}, {}
    for case in cases:
        for route in ("direct", "forced"):
            key = "/".join((*case[:2], route))
            assert key not in rows
            rows[key] = play(agent, case, route)
            totals.setdefault(case[0], Counter())[rows[key]["outcome"]] += 1
    assert hashlib.sha256(path.read_bytes()).hexdigest() == pin
    return dict(sha256=pin, cases=len(rows), totals=totals,
                failures=[k for k, v in rows.items() if not v["correct"]]), rows


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("--control", type=Path)
    p.add_argument("--check", action="store_true", help="Reject any lost control or new incorrect order.")
    opt = p.parse_args()
    result, trial = run(opt.source)
    if opt.control:
        previous, control = run(opt.control)
        result["control"] = previous["sha256"]
        result["changed"] = {k: [control[k], v] for k, v in trial.items() if v != control[k]}
        result["lost"] = [k for k, v in trial.items() if control[k]["correct"] and not v["correct"]]
        result["new_wrong"] = [k for k, v in trial.items() if v["outcome"] == "wrong" and control[k]["outcome"] != "wrong"]
    print(json.dumps(result, indent=2))
    if opt.check:
        assert opt.control and not result["lost"] and not result["new_wrong"]
