import sys; sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-single")
import lib16, live16, goals16
from lib16 import A, MP
name = sys.argv[1]; slot = sys.argv[2]; kw = dict(a.split("=",1) for a in sys.argv[3:])
g = goals16.ALL[name](unit=kw.get("unit","US cents"), clauses=kw.get("clauses","1")=="1")
tools = None
if kw.get("decl"):
    tools = live16.live_tools({"find_goods": live16.DESC["find_goods"]+" "+kw["decl"], "detail_product": live16.DESC["detail_product"]+" "+kw["decl"]})
w = live16.LiveWorld(g["query"], g["products"], tools=tools)
if "pref" in kw:
    base_shop = w.default_shopper
    w.shopper = lambda t: base_shop(t) if base_shop(t).startswith("Yes") else kw["pref"]
m = live16.LiveModel(w, g["contract"], g["conditions"], g["kind"], declare_currency=kw.get("decl"))
with MP():
    r = live16.run(w, m, A[slot])
print(slot, name, r.outcome, "steps", r.steps, "inf", r.inference)
print("calls", r.calls); print("roles", r.roles); print("blocked", r.blocked)
print("compile_errors", m.compile_errors)
for e in r.events:
    if e.get("event") not in ("inference",): print("  ev", {k:v for k,v in e.items() if k not in ("family","implementation")})
print("messages", r.messages)
