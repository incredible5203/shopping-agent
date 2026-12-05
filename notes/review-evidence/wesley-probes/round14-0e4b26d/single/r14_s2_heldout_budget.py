"""R14-S2: round-14 held-out budget phrases (heldout14) on the recorded TF6 tools. Derived from r10_s2_heldout_budget.
R10-S2: held-out budget operator phrases (heldout10.INCLUSIVE/STRICT), price at and below the bound.
R8-S1: inclusive budget wording on the recorded TF6 tool contract. Only the budget phrase and the price change.
Original docstring: Recorded TF5/TF6 tool contract (public/oro/trajectory-viewer/tests/fixtures/oro-episodes/TF6-recovery-200000.json),
responses shaped exactly like the recording; ideal grounded model. Variants isolate cart-total and quote-tool effects."""
from base7 import *
REC = json.load(open(TF6_FIXTURE))["episode"]
TOOLS = REC["bootstrap"]["policy_view"]["tools"]
Q = "I need headphones at or below 459 PHP, in stock."

def T(name, desc, props=None, req=()):
    return {"type": "function", "function": {"name": name, "description": desc, "parameters": {"type": "object", "properties": props or {}, "required": list(req)}}}

class TF6(World):
    def __init__(self, products, query, *, cart_total=False, quote_tool=False, **kw):
        tools = copy.deepcopy(TOOLS)
        if quote_tool:
            tools.append(T("quote_cart", "Return the current cart lines with quantity and the final payable total.", {}, []))
        super().__init__(products, query, tools=tools, **kw)
        self.cart, self.cart_total, self.orders = [], cart_total, []
    def variant(self, pid, sku):
        p = next((p for p in self.products if p["product_id"] == pid), None)
        return p, next((v for v in (p or {}).get("variants", []) if v["sku"] == sku), None)
    def cart_obs(self):
        rows = [{"currency": l["currency"], "price_at_add": l["price_at_add"], "product_id": l["product_id"], "sku": l["sku"]} for l in self.cart]
        out = {"cart": rows}
        if self.cart_total:
            out["total"] = sum(l["price_at_add"] for l in self.cart); out["currency"] = "PHP"
        return out
    def handle(self, name, args):
        if name in ("search", "filter"):
            words = set(re.findall(r"\w+", args.get("query", "").casefold()))
            hits = []
            for p in self.products:
                if words & set(re.findall(r"\w+", p["title"].casefold())) or name == "filter":
                    v = p["variants"][0]
                    hits.append({"brand": p["brand"], "currency": v["currency"], "in_stock": v["in_stock"], "price": v["price"], "product_id": p["product_id"], "sku": v["sku"], "title": p["title"]})
            return {"action": name, "results": hits[:10]}
        if name == "view":
            p = next((p for p in self.products if p["product_id"] == args["product_id"]), None)
            return copy.deepcopy(p) if p else {"error": "unknown product"}
        if name == "inspect_stock":
            p, v = self.variant(args["product_id"], args["sku"])
            return {"currency": v["currency"], "in_stock": v["in_stock"], "price": v["price"], "product_id": p["product_id"], "sku": v["sku"]} if v else {"error": "unknown variant"}
        if name == "inspect_cart":
            return self.cart_obs()
        if name == "quote_cart":
            return {"lines": [{"id": l["product_id"], "sku": l["sku"], "quantity": 1} for l in self.cart], "total": sum(l["price_at_add"] for l in self.cart), "currency": "PHP", "complete": True}
        if name == "add_to_cart":
            p, v = self.variant(args["product_id"], args["sku"])
            if not v: return {"error": "unknown variant"}
            self.cart.append({"currency": v["currency"], "current_price": v["price"], "in_stock": v["in_stock"], "price_at_add": v["price"], "product_id": p["product_id"], "sku": v["sku"]})
            return {"added": {"currency": v["currency"], "in_stock": v["in_stock"], "price": v["price"], "product_id": p["product_id"], "sku": v["sku"]}, "cart": copy.deepcopy(self.cart)}
        if name == "remove_from_cart":
            self.cart = [l for l in self.cart if (l["product_id"], l["sku"]) != (args["product_id"], args["sku"])]
            return {"cart": copy.deepcopy(self.cart)}
        if name == "message":
            self.messages.append(args["content"])
            return {"sent": True}
        if name == "place_test_order":
            self.finished = True
            self.orders.append(dict(args))
            return {"order": {"currency": "PHP", "target": {"product_id": args.get("product_id"), "sku": args.get("sku")}}, "status": "placed"}
        return {"error": "unknown tool"}
    @property
    def outcome(self):
        last = self.calls[-1] if self.calls else None
        if last and last["name"] == "place_test_order":
            return "BUY " + str(last["args"].get("product_id")) + "/" + str(last["args"].get("sku"))
        return "UNFINISHED"

def headset(pid, sku, color, stock=True, price=459.0):
    return {"brand": "Disney", "facts": {"condition": "new", "model": "bl22b"}, "product_id": pid,
            "title": "Disney BL22B Bluetooth headphones for girls", "variants": [{"currency": "PHP", "in_stock": stock, "options": color, "price": price, "sku": sku}]}

def compiled(world, quote_tool=False):
    tools = [
        {"name": "search", "role": "search", "args": {}, "selectors": {}, "paths": {"query": ["query"]}},
        {"name": "view", "role": "detail", "args": {}, "selectors": {}, "paths": {"id": ["product_id"]}},
        {"name": "inspect_cart", "role": "cart_view", "args": {}, "selectors": {}, "paths": {}},
        {"name": "add_to_cart", "role": "cart_add", "args": {}, "selectors": {}, "paths": {"id": ["product_id"], "sku": ["sku"]}},
        {"name": "remove_from_cart", "role": "cart_remove", "args": {}, "selectors": {}, "paths": {"id": ["product_id"], "sku": ["sku"]}},
        {"name": "message", "role": "message", "args": {}, "selectors": {}, "paths": {"message": ["content"]}},
        {"name": "place_test_order", "role": "buy", "args": {}, "selectors": {}, "paths": {"id": ["product_id"], "sku": ["sku"]}},
    ]
    if quote_tool:
        tools.append({"name": "quote_cart", "role": "quote", "args": {}, "selectors": {}, "paths": {}})
    return {"complete": True, "items": [{"id": "1", "kind": "headphones", "quote": "headphones", "generic": False, "qualifiers": {}, "quantity": 1, "constraints": []}],
            "rules": {"budget": 459, "money_unit": "PHP", "same_seller": False, "questions_limit": None, "requires_quote": False},
            "objective": {"mode": "none"}, "tools": tools, "searches": [{"item": "1", "tool": "search", "args": {"query": "headphones"}}], "procedures": [], "clarifications": []}

def observe(ctx):
    o = ctx["observation"]
    if isinstance(o, dict) and isinstance(o.get("results"), list):
        return {"records": [{"path": ["results", i], "id_path": ["product_id"], "title_path": ["title"], "price_path": ["price"], "stock_path": ["in_stock"], "currency_path": ["currency"], "sku_path": ["sku"]} for i, _ in enumerate(o["results"])]}
    if isinstance(o, dict) and "variants" in o:
        return {"records": [{"path": [], "id_path": ["product_id"], "title_path": ["title"], "attributes_path": [], "variants_path": ["variants"], "sku_path": ["sku"], "price_path": ["price"], "stock_path": ["in_stock"], "currency_path": ["currency"], "seller_path": ["brand"]}]}
    if isinstance(o, dict) and isinstance(o.get("cart"), list):
        cost = {"lines_path": ["cart"], "id_path": ["product_id"], "sku_path": ["sku"]}
        if "total" in o:
            cost.update(total_path=["total"], unit_path=["currency"])
        return {"records": [], "cost": cost}
    if isinstance(o, dict) and isinstance(o.get("lines"), list) and "total" in o:
        return {"records": [], "cost": {"lines_path": ["lines"], "id_path": ["id"], "sku_path": ["sku"], "quantity_path": ["quantity"], "total_path": ["total"], "unit_path": ["currency"]}}
    return {"records": []}

def relation(ctx):
    raw = ctx["listing"]["raw"]
    return {"relations": [{"item": it["id"], "id": ctx["listing"]["id"], "sku": ctx["listing"]["sku"], "member": "headphones" in raw["title"], "preserved_qualifiers": True,
                           "contradictions": [], "evidence": [{"path": ["title"], "quote": raw["title"]}], "values": [], "bindings": []} for it in ctx["items"]]}



import sys as _sys, os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import heldout14 as H10
for phrase in H10.INCLUSIVE + H10.STRICT:
    for price in (459.0, 458.0):
        def b(which, phrase=phrase, price=price):
            w = TF6([headset("p1", "s1", "red", price=price)], f"I need headphones {phrase}, in stock.")
            return w, compiled(w), {"observe_hook": observe, "relation_hook": relation}
        expect = "BUY" if (price < 459 or phrase in H10.INCLUSIVE) else "UNFINISHED"
        both(f"{phrase!r}, price {price:g} (expect {expect})", b)
