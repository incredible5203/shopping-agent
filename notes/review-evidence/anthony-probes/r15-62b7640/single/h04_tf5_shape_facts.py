"""Area 1, recorded-shape check: TF5-style monitors whose distinguishing properties live in product
`facts` (as in the public TF5 fixture: facts {condition, display, model, navigation, size}; variants carry
only options/price/stock). Hidden need: screen size 27. Sweep: no hint / request hint ("size might matter")
with the request model's clarifications[] naming field size or @product.size; question budget 2 / unstated.
Matched controls: same catalog with size moved into the variant attributes; need stated in the request."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from alib import ENGINES, World, product, run, line

SIZE = {"field": "size", "value": "27", "aliases": ["size", "screen size", "inches", "inch"], "say": "the screen size must be 27 inches",
        "say_refusal": "I need a 27-inch screen"}

def monitors(where):
    def mk(pid, title, price, size, display, model):
        facts = {"condition": "new", "display": display, "model": model, "navigation": "hdmi"}
        attrs = None
        if where == "facts":
            facts["size"] = size
        else:
            attrs = {"size": size}
        return product(pid, title, price, facts=facts, options=model, attributes=attrs)
    return [mk("m1", "Koorui 24E3 165 Hz gaming monitor", 6999, "24", "1920 x 1080", "24e3"),
            mk("m2", "Koorui 27E1 165 Hz gaming monitor", 8999, "27", "2560 x 1440", "27e1")]

def go(e, label, where, ql, hint=None, clar_field=None, stated=None, binding=None):
    q = "I want a gaming monitor at or below 12599 PHP, in stock." + (f" {hint}." if hint else "") + (f" You can ask me at most {ql} questions." if ql else "")
    cons = [{"id": "c1", "field": stated, "op": "eq", "value": "27", "unit": "", "hard": True, "quote": "27-inch", "exact": False}] if stated else None
    if stated:
        q = q.replace("a gaming monitor", "a 27-inch gaming monitor")
    w = World(q, monitors(where), budget=12599, qlimit=ql, kind="gaming monitor", needs=[dict(SIZE)], constraints=cons,
              binding=binding or ("facts" if where == "facts" else "attributes"))
    mut = None
    if clar_field:
        def mut(c, ctx):
            c["clarifications"] = [{"item": "1", "field": clar_field, "hint_quote": hint}]
    r = run(w, e, contract_mutator=mut)
    ok = bool(w.orders) and w.meets_needs(w.orders[-1]["pid"], w.orders[-1]["sku"])
    asked = any("size" in (m or "").casefold() for m in w.messages)
    v = "CORRECT" if ok else ("STOP (no order)" if not w.orders else "WRONG (asked)" if asked else "WRONG (no question)")
    print(line(f"{e} {label}", r, v))
    return v, r

ROWS = []
for e in ENGINES:
    for ql in (2, None):
        for label, kw in (("facts, no hint", dict(where="facts")),
                          ("facts, hint + clarifications field=size", dict(where="facts", hint="Size might matter", clar_field="size")),
                          ("facts, hint + clarifications field=@product.size", dict(where="facts", hint="Size might matter", clar_field="@product.size")),
                          ("CONTROL size in variant attributes, no hint", dict(where="vattr")),
                          ("CONTROL facts, need stated, field=@product.size", dict(where="facts", stated="@product.size"))):
            v, r = go(e, f"{label} q={ql}", ql=ql, **kw)
            ROWS.append((label, ql, e, v, r.steps, len(r.messages), r.inference))
print("\n== Summary (scenario, qlimit, engine, verdict, steps, messages, inference)")
for row in ROWS:
    print("  ", row)
