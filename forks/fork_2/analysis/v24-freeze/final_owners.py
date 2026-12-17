"""Fresh targeted overlap and price controls. Run from private/oro, with a source path."""
import hashlib
import json
from pathlib import Path
import runpy
import sys

fx = runpy.run_path("forks/fork_2/analysis/v21-instruments/fixture_store.py")
source = Path(sys.argv[1])
agent = fx["load"](str(source.resolve()))


def test(request, needs, basket, cap, raw, mode):
    rows, cart = [], {}
    for i, (q, attrs) in enumerate(basket):
        color, material = {"g": ("green", "cotton"), "w": ("white", "cotton"), "s": ("green", "silk")}[attrs]
        ident = f"p-f{i}"
        row = fx["LIB"]["listing"](ident, "Towels", 81+i, {"color": color, "material": material})
        rows.append(dict(row, title=color.title()+" "+material+" towel", in_stock=5))
        cart[ident] = q
    values = {"g": ["color: green"], "w": ["color: white"], "c": ["material: cotton"], "-": []}
    items = [("towel", "Towels", q, values[attr]) for q, attr in needs]
    store = fx["Store"](rows)
    ep = fx["episode"](*agent, store, [] if raw else items, budget=cap, steps=32)
    ep.request = request
    ep.brief["budget_unit"] = "US cents"
    if raw:
        ep.brief.update(items=[dict(name=i[0],shelf=i[1],quantity=i[2],musts=i[3]) for i in items], budget=cap)
        ep.read_items(ep.brief)
    if mode == "direct":
        assert ep.run_cart(cart, [], 1) and store.cart == cart
        ep.act(ep.roles["buy"], {})
    else:
        ep.finish()
    return dict(order=store.ended, parsed=[(x.qty,x.musts) for x in ep.items], calls=store.calls, model=len(ep.model_rows))


prefix = "Buy two green towels from two different listings and one "
g3 = [(1,"g"), (1,"g"), (1,"g")]
items = [(2,"g"), (1,"c")]
cases = [
    ("overlap with extra eligible ID", "cotton towel.", items, g3, 246, True),
    ("overlap with unspecified extra", "towel.", [(2,"g"), (1,"-")], g3, 246, True),
    ("unassignable third demand", "cotton towel.", items, [(2,"s"),(1,"g")], 244, False),
    ("mandatory reference", "white towel from one of those listings.", [(2,"g"),(1,"w")], [(1,"g"),(1,"g"),(1,"w")], 246, False),
    ("affordable alternative", "white towel.", [(2,"g"),(1,"w")], [(1,"g"),(1,"g"),(1,"w")], 246, True),
    ("price cap", "white towel.", [(2,"g"),(1,"w")], [(1,"g"),(1,"g"),(1,"w")], 245, False),
]
report = {}
for name, rest, items, basket, cap, ok in cases:
    for split in (False, True):
        for raw in (False, True):
            demand = [(1,"g"), (1,"g"), items[-1]] if split else items
            row = test(prefix+rest, demand, basket, cap, raw, "direct")
            charges = [s for s in row["calls"] if s.startswith("checkout")]
            row["correct"] = charges == ([f"checkout {cap}"] if ok else [])
            report[f"{name}/{int(split)}/{int(raw)}"] = row
print(json.dumps(dict(source=hashlib.sha256(source.read_bytes()).hexdigest(),
                      failures=[k for k,r in report.items() if not r["correct"]], cases=report), indent=2))
