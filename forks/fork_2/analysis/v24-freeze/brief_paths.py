"""Use the normal brief reader and finish path with an empty cart and a scripted shelf."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import runpy
import sys

fx = runpy.run_path("forks/fork_2/analysis/v21-instruments/fixture_store.py")
source = Path(sys.argv[1])
agent = fx["load"](str(source.resolve()))


def play(encoding, kind, extra, reverse, scenario, sparse):
    shelf = []
    for i, cost in enumerate((101, 109, 127)):
        stock = 1 if scenario == "singles" else 3
        color = "yellow" if scenario == "wrong first" and i == 0 else "red"
        row = fx["LIB"]["listing"](f"p-z{i}", "Lanterns", cost, {"color": color, "style": "paper"})
        shelf.append(dict(row, title=f"{color.title()} paper lantern", in_stock=stock))
    if extra:
        row = fx["LIB"]["listing"]("p-zz", "Trays", 31, {"color": "white"} if sparse else {"color": "white", "material": "wood"})
        shelf.append(dict(row, title="White tray", in_stock=3))
    store = fx["Store"](shelf[::-1] if reverse else shelf)
    request = "Please get two red lanterns from " + ("the same listing" if kind == "same" else "two different listings")
    if extra:
        request += " and one white tray"
    prices = {r["item_id"]: r["price"] for r in shelf}
    first = int(scenario == "wrong first")
    want = {f"p-z{first}": 2} if kind == "same" else {f"p-z{first}": 1, f"p-z{first+1}": 1}
    if extra:
        want["p-zz"] = 1
    total = sum(prices[i] * q for i, q in want.items())
    cap = total - int(scenario == "over cap")
    items = [dict(name="lantern", shelf="Lanterns", quantity=q, musts=["color: red"])
             for q in ([2] if encoding == "aggregate" else [1, 1])]
    if extra:
        items.append(dict(name="tray", shelf="Trays", quantity=1, musts=["color: white"]))
    ep = fx["episode"](*agent, store, [], budget=cap, steps=32)
    ep.request = request + "."
    ep.brief.update(items=items, budget=cap, budget_unit="US cents")
    ep.read_items(ep.brief)
    ep.finish()
    expected = scenario != "over cap" and not (kind == "same" and scenario == "singles")
    charges = [row for row in store.calls if row.startswith("checkout")]
    valid = store.ended == ("bought", want) and charges == [f"checkout {total}"] if expected else (
        store.ended == ("declined", {}) and not charges)
    return dict(correct=valid, charged=bool(charges), wanted=want if expected else {}, actual=store.ended,
                calls=store.calls, request=ep.request, remaining=ep.left(), model=len(ep.model_rows),
                parsed=[(i.name, i.qty) for i in ep.items])


report = {}
for sparse in (False, True):
    cases = {}
    for key in product(("aggregate", "split"), ("same", "distinct"), (True,) if sparse else (True, False),
                       (True, False), ("standard", "singles", "wrong first", "over cap")):
        row = play(*key, sparse)
        assert row["remaining"] >= 0
        cases[str(key)] = row
    report["sparse" if sparse else "full"] = dict(
        cases=len(cases), passed=sum(row["correct"] for row in cases.values()),
        wrong=sum(row["charged"] and not row["correct"] for row in cases.values()),
        declined=sum(row["actual"] == ("declined", {}) for row in cases.values()),
        model=sum(row["model"] for row in cases.values()),
        failed=[key for key, row in cases.items() if not row["correct"]])
print(json.dumps(dict(source=sha256(source.read_bytes()).hexdigest(), results=report), indent=2))
if "--check" in sys.argv:
    assert report["full"]["passed"] == 64
    assert report["sparse"]["declined"] == 32
