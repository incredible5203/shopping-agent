"""TF5 ranking request ("around 12599 PHP" + Pareto objective) on real TF5 tool schemas."""
import copy
from harness import World, ScriptedModel, TF5, run

Q = TF5["query"]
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
OBJECTIVE = {"mode": "pareto", "scope": "item", "criteria": [{"field": "refresh_rate", "direction": "max"}, {"field": "size", "direction": "max"}, {"field": "@price", "direction": "min"}],
             "global": True, "entire_frontier": False,
             "quote": "do not choose an option that is strictly worse than another available gaming monitor on refresh rate, screen size, and price"}
DEBT_QUOTE = "Want a gaming monitor around 12599 PHP, in stock"


def contract(budget=12599, partial=False, global_=True):
    c = {"complete": True, "coverage_complete": True,
         "items": [{"id": "1", "kind": "gaming monitor", "quote": "gaming monitor", "quantity": 1, "generic": False, "constraints": []}],
         "rules": {"budget": budget, "budget_strict": False, "money_unit": "PHP", "questions_limit": 4, "requires_quote": False},
         "objective": dict(OBJECTIVE, **{"global": global_}),
         "tools": copy.deepcopy(TOOLS), "searches": [{"item": "1", "tool": "search", "args": {"query": "gaming monitor"}}], "procedures": []}
    if partial:
        c.update(complete=False, partial_reason="monetary_relation",
                 money_debts=[{"quote": DEBT_QUOTE, "amount": 12599, "literal_unit": "PHP", "unit": "PHP"}])
        c["rules"]["budget"] = None
        c["clauses"] = [
            {"quote": DEBT_QUOTE, "kind": "unresolved", "targets": ["budget"]},
            {"quote": "gaming monitor", "kind": "hard", "targets": ["1"]} if Q.count("gaming monitor") == 1 else {"quote": "Want a gaming monitor", "kind": "hard", "targets": ["1"]},
            {"quote": "in stock", "kind": "hard", "targets": ["stock"]},
            {"quote": "I care most about high refresh rate; a bigger screen is nice but secondary, and I'd rather not overspend for size alone", "kind": "objective", "targets": ["objective"]},
            {"quote": "Please compare the tradeoffs and do not choose an option that is strictly worse than another available gaming monitor on refresh rate, screen size, and price", "kind": "objective", "targets": ["objective"]},
        ]
    return c


class TF5Model(ScriptedModel):
    def output(self, payload, context):
        if "observation" in context and "tool" in context and isinstance(context["observation"], dict) and "variants" in context["observation"]:
            return {"records": [{"path": [], "id_path": ["product_id"], "title_path": ["title"], "variants_path": ["variants"], "sku_path": ["sku"],
                                 "price_path": ["price"], "currency_path": ["currency"], "stock_path": ["in_stock"], "attributes_path": ["facts"]}], "events": []}
        if "listing" in context:
            l = context["listing"]; title = l["raw"]["title"]
            return {"relations": [{"item": "1", "id": l["id"], "sku": l["sku"], "member": "Gaming Monitor".casefold() in title.casefold(),
                                   "preserved_qualifiers": True, "contradictions": [], "evidence": [{"path": ["title"], "quote": title}], "values": []}]}
        return super().output(payload, context)


def show(label, r, w):
    print(f"[{label}] outcome={r.outcome} env_steps={r.steps} inference_calls={r.inference}")
    print("    calls:", r.calls)
    print("    messages:", w.messages)
    print("    blocked:", sorted(set(b for b in r.blocked if b)))
    print("    compile_error/episode:", r.episode)


def world(reply="Up to 12599 PHP."):
    w = World(policy=TF5, products=PRODUCTS)
    w.shopper = lambda text: reply if text.startswith("Budget meaning only") else "Yes."
    return w

# E1: natural decode (budget 12599 inclusive) -> rejected twice at compile
w = world(); show("E1 decode budget=12599", run(w, TF5Model(w, contract())), w)
# E2: honest decode (no cap, budget null) -> rejected twice at compile
w = world(); show("E2 decode budget=null", run(w, TF5Model(w, contract(budget=None))), w)
# E3: perfect partial-money protocol + a natural shopper restatement
w = world("Around 12599 PHP is my target; I can stretch a little for a noticeably better refresh rate.")
show("E3 partial protocol, natural reply", run(w, TF5Model(w, contract(partial=True))), w)
# E4: perfect partial-money protocol + regex-friendly reply, objective global=True (top-k search)
w = world("Up to 12599 PHP."); show("E4 partial + 'Up to 12599 PHP.' + global objective", run(w, TF5Model(w, contract(partial=True))), w)
# E5: same with global=False
w = world("Up to 12599 PHP."); show("E5 partial + 'Up to 12599 PHP.' + local objective", run(w, TF5Model(w, contract(partial=True, global_=False))), w)
