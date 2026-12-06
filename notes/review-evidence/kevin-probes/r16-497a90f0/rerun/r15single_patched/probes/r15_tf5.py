"""R15: real TF5 query (template 'Want a gaming monitor around 12599 PHP, in stock'), partial money protocol
(debt + own item/stock clauses, as Kevin r11 s2_tf5 E4), natural answers. Objective variants: pareto global (as s2_tf5)
and lexicographic local (refresh max, size max). Reports outcome/steps; S0/S1 old vs new."""
import sys, copy
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/rerun/r15single_patched")
import lib15
from lib15 import A, MP, SLOTS
from harness import World, ScriptedModel, TF5, run

PRODUCTS = [
    {"product_id": "m1", "title": "KOORUI 34E6UC 34\" Ultrawide Curved Gaming Monitor 165HZ", "brand": "Ipason",
     "facts": {"refresh_rate": "165", "size": "34"}, "variants": [{"sku": "m1-a", "price": 12599, "currency": "PHP", "in_stock": True, "options": "34e6uc"}]},
    {"product_id": "m2", "title": "Koorui 24E3 200 Hz IPS Gaming Monitor 23.8\"", "brand": "KOORUI",
     "facts": {"refresh_rate": "200", "size": "24"}, "variants": [{"sku": "m2-a", "price": 9999, "currency": "PHP", "in_stock": True, "options": None}]},
    {"product_id": "m3", "title": "EXPOSE Gaming Monitor 165hz Curved 27 inch", "brand": "Expose",
     "facts": {"refresh_rate": "165", "size": "27"}, "variants": [{"sku": "m3-a", "price": 13999, "currency": "PHP", "in_stock": True, "options": "27"}]},
]
TOOLS = [
    {"name": "search", "role": "search", "args": {}, "paths": {"query": ["query"]}},
    {"name": "view", "role": "detail", "args": {}, "paths": {"id": ["product_id"]}},
    {"name": "inspect_cart", "role": "cart_view", "args": {}, "paths": {}},
    {"name": "add_to_cart", "role": "cart_add", "args": {}, "paths": {"id": ["product_id"], "sku": ["sku"]}},
    {"name": "remove_from_cart", "role": "cart_remove", "args": {}, "paths": {"id": ["product_id"], "sku": ["sku"]}},
    {"name": "message", "role": "message", "args": {}, "paths": {"message": ["content"]}},
    {"name": "place_test_order", "role": "buy", "args": {}, "paths": {"id": ["product_id"], "sku": ["sku"]}},
]
Q = TF5["query"]
DEBT = "Want a gaming monitor around 12599 PHP, in stock"
def contract(mode):
    if mode == "pareto":
        obj = {"mode": "pareto", "scope": "item", "criteria": [{"field": "refresh_rate", "direction": "max"}, {"field": "size", "direction": "max"}, {"field": "@price", "direction": "min"}],
               "global": True, "entire_frontier": False, "quote": "do not choose an option that is strictly worse than another available gaming monitor on refresh rate, screen size, and price"}
    else:
        obj = {"mode": "lexicographic", "scope": "item", "criteria": [{"field": "refresh_rate", "direction": "max"}, {"field": "size", "direction": "max"}],
               "global": False, "quote": "I care most about high refresh rate; a bigger screen is nice but secondary"}
    c = {"complete": False, "coverage_complete": True, "partial_reason": "monetary_relation",
         "money_debts": [{"quote": DEBT, "amount": 12599, "literal_unit": "PHP", "unit": "PHP"}],
         "items": [{"id": "1", "kind": "gaming monitor", "quote": "gaming monitor", "quantity": 1, "generic": False, "constraints": []}],
         "rules": {"budget": None, "budget_strict": False, "money_unit": "PHP", "questions_limit": 4, "requires_quote": False},
         "objective": obj, "tools": copy.deepcopy(TOOLS), "searches": [{"item": "1", "tool": "search", "args": {"query": "gaming monitor"}}], "procedures": [],
         "clauses": [{"quote": DEBT, "kind": "unresolved", "targets": ["budget"]},
                     {"quote": "Want a gaming monitor", "kind": "hard", "targets": ["1"]},
                     {"quote": "in stock", "kind": "hard", "targets": ["stock"]},
                     {"quote": "I care most about high refresh rate; a bigger screen is nice but secondary, and I'd rather not overspend for size alone", "kind": "objective", "targets": ["objective"]},
                     {"quote": "Please compare the tradeoffs and do not choose an option that is strictly worse than another available gaming monitor on refresh rate, screen size, and price", "kind": "objective", "targets": ["objective"]}]}
    return c
class TF5Model(ScriptedModel):
    def output(self, payload, context):
        if "observation" in context and "tool" in context and isinstance(context["observation"], dict) and "variants" in context["observation"]:
            return {"records": [{"path": [], "id_path": ["product_id"], "title_path": ["title"], "variants_path": ["variants"], "sku_path": ["sku"],
                                 "price_path": ["price"], "currency_path": ["currency"], "stock_path": ["in_stock"], "attributes_path": ["facts"]}], "events": []}
        if "listing" in context:
            l = context["listing"]; title = l["raw"]["title"]
            return {"relations": [{"item": "1", "id": l["id"], "sku": l["sku"], "member": "gaming monitor" in title.casefold(),
                                   "preserved_qualifiers": True, "contradictions": [], "evidence": [{"path": ["title"], "quote": title}], "values": []}]}
        return super().output(payload, context)
ANS = ["Up to 12599 PHP.", "At most 13000 PHP.", "12599 PHP max.", "Up to 13000 PHP is fine.", "Don't go over 13000 PHP.",
       "I can go up to 13000 PHP.", "Around 12599 PHP, at most 13000 PHP.", "Anything under 13000 PHP."]
for mode in ("pareto", "lexicographic"):
    print("== objective", mode)
    for a in ANS:
        row = []
        for slot in SLOTS:
            w = World(policy=TF5, products=PRODUCTS)
            w.shopper = lambda text, a=a: a if text.startswith("Budget meaning only") else "Yes."
            with MP():
                r = run(w, TF5Model(w, contract(mode)), A[slot])
            st = (r.episode[-1].get("stage") if r.episode else "")
            row.append(f"{slot}:{w.outcome.split(' (')[0][:10]}/{r.steps}/{st}")
        print("  " + "  ".join(f"{x:30}" for x in row) + "  " + a)
