"""R8-S6: round-7 r04 with the request budget phrase changed from "at or below" to "at most" (isolates the declaration path
from the at-or-below finding). Original docstring: Parent-level product facts under the recorded TF6 tool contract.
TF6 'view' returns {brand, facts:{condition, model}, product_id, title, variants:[{sku, price, currency, in_stock, options}]};
its description says 'View one product, raw product facts, and its variants (sku, current price, current stock)'.
A hard condition on a PRODUCT-level fact (brand / model / condition) is never stored on the variant.
Controls: no product-level condition; an explicit invariance declaration in the view description."""
from base7 import *
import q02_tf6_faithful as T   # reuses the recorded-contract world (its own module-level run is harmless)
AG = with_history()

def compiled(constraint):
    c = T.compiled(None)
    c["items"][0]["constraints"] = [constraint] if constraint else []
    return c

def observe_factory(attributes_path, shared=None):
    def observe(ctx):
        o = ctx["observation"]
        if isinstance(o, dict) and "variants" in o:
            rec = {"path": [], "id_path": ["product_id"], "title_path": ["title"], "attributes_path": attributes_path, "variants_path": ["variants"],
                   "sku_path": ["sku"], "price_path": ["price"], "stock_path": ["in_stock"], "currency_path": ["currency"]}
            if shared:
                rec["shared_attributes"] = shared
            return {"records": [rec]}
        return T.observe(ctx)
    return observe

QUERY = "I need new Disney BL22B headphones at most 459 PHP, in stock."
def run_case(label, constraint, attributes_path, shared=None, description_extra=""):
    def b(which):
        w = T.TF6([T.headset("p1", "s1", "red")], QUERY)
        if description_extra:
            for t in w.tools:
                if t["function"]["name"] == "view":
                    t["function"]["description"] += description_extra
        return w, compiled(constraint), {"observe_hook": observe_factory(attributes_path, shared), "relation_hook": T.relation}
    run_all(label, b, AG)

BRAND = {"id": "c-brand", "field": "brand", "op": "eq", "value": "Disney", "unit": "", "hard": True, "quote": "Disney", "exact": False}
MODEL = {"id": "c-model", "field": "model", "op": "eq", "value": "bl22b", "unit": "", "hard": True, "quote": "BL22B", "exact": False}
COND = {"id": "c-new", "field": "condition", "op": "eq", "value": "new", "unit": "", "hard": True, "quote": "new", "exact": False}
print("--- control: no product-level condition")
run_case("TF6, no condition", None, [])
print("--- hard condition on top-level parent 'brand' (variant attributes = variant record)")
run_case("TF6, brand eq Disney, attributes_path []", BRAND, [])
print("--- hard condition on parent facts (attributes_path ['facts'])")
run_case("TF6, facts.model eq bl22b, attributes_path ['facts']", MODEL, ["facts"])
run_case("TF6, facts.condition eq new, attributes_path ['facts']", COND, ["facts"])
print("--- with an explicit invariance declaration added to the view description")
DECL = " The brand, model and condition are the same for all variants."
run_case("TF6+decl, brand eq Disney, shared brand", BRAND, [], shared={"brand": {"path": ["brand"], "quote": "The brand, model and condition are the same for all variants."}}, description_extra=DECL)
run_case("TF6+decl, facts.model, shared model", MODEL, ["facts"], shared={"model": {"path": ["facts", "model"], "quote": "The brand, model and condition are the same for all variants."}}, description_extra=DECL)

print("--- declaration present but capitalised field word ('Brand ...') -> case-sensitive name check")
DECL2 = " Brand is the same for all variants."
run_case("TF6+decl 'Brand is the same for all variants.'", BRAND, [], shared={"brand": {"path": ["brand"], "quote": "Brand is the same for all variants."}}, description_extra=DECL2)
print("--- plain order tool with sku (no cart); parent brand=Acme, variants differ by colour only; condition brand eq Acme")
class VW(World):
    def handle(self, name, args):
        if name == "view_item" and args["id"] == "p1":
            return {"id": "p1", "title": "Acme widget", "category": "widgets", "brand": "Acme",
                    "variants": [{"sku": "red-1", "price": 30, "currency": "credits", "stock": 5, "color": "red"},
                                 {"sku": "blue-1", "price": 35, "currency": "credits", "stock": 5, "color": "blue"}]}
        if name == "search":
            return {"results": [{"id": "p1", "title": "Acme widget", "price": 30}]}
        if name == "order":
            self.finished = True
            return {"status": "ordered", "id": args["id"], "sku": args.get("sku")}
        return super().handle(name, args)
    @property
    def outcome(self):
        last = self.calls[-1] if self.calls else None
        return ("BUY " + last["args"]["id"] + "/" + str(last["args"].get("sku"))) if last and last["name"] == "order" else "UNFINISHED"
def bp(which):
    tools = plain_tools(); tools[3]["function"]["parameters"]["properties"]["sku"] = {"type": "string"}
    w = VW([product("p1", "Acme widget", 30)], "Buy one red Acme widget under 100 credits.", tools=tools)
    c = contract(w, kind="widget", quote="red Acme widget", query="widget",
                 constraints=[{"id": "c-color", "field": "color", "op": "eq", "value": "red", "unit": "", "hard": True, "quote": "red", "exact": False},
                              {"id": "c-brand", "field": "brand", "op": "eq", "value": "Acme", "unit": "", "hard": True, "quote": "Acme", "exact": False}])
    next(t for t in c["tools"] if t["role"] == "buy")["paths"]["sku"] = ["sku"]
    def obs(ctx):
        o = ctx["observation"]
        if isinstance(o, dict) and "variants" in o:
            return {"records": [{"path": [], "id_path": ["id"], "title_path": ["title"], "category_path": ["category"], "attributes_path": [], "variants_path": ["variants"],
                                 "sku_path": ["sku"], "price_path": ["price"], "stock_path": ["stock"], "currency_path": ["currency"]}]}
        return None
    def rel(ctx):
        raw = ctx["listing"]["raw"]
        return {"relations": [{"item": "1", "id": raw["id"], "sku": ctx["listing"]["sku"], "member": True, "preserved_qualifiers": True, "contradictions": [],
                               "evidence": [{"path": ["title"], "quote": raw["title"]}], "values": [], "bindings": []}]}
    return w, c, {"observe_hook": obs, "relation_hook": rel}
run_all("plain+sku, parent brand Acme, red-1/blue-1 own colour", bp, AG, show_messages=True)
