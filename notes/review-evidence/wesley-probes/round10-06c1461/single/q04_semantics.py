"""Membership refusal, NOT-tree atom questions, parent field fallback, unparseable listing, search error."""
from base7 import *
Q = "Buy one red widget under 100 credits. Ask me for approval before you buy."

print("--- 1. relation says member=null for w1 (cheaper); shopper answers the membership question 'No, that is not what I want.'")
def b1(which):
    w = World([product("w1", "Red widget holder", 40), product("w2", "Red widget", 45)], Q,
              shopper=lambda m, w: "No, that is not what I want." if "w1" in m and ("satisf" in m or "Does" in m) else "Yes.")
    def rel(ctx):
        raw = ctx["listing"]["raw"]
        return {"relations": [{"item": "1", "id": raw["id"], "sku": ctx["listing"]["sku"], "member": None if raw["id"] == "w1" else True, "preserved_qualifiers": True, "contradictions": [],
                               "evidence": [{"path": ["title"], "quote": raw["title"]}], "values": [], "bindings": []}]}
    return w, contract(w, approval="Ask me for approval before you buy"), {"relation_hook": rel}
both("membership unknown for w1, shopper says No", b1, show_messages=True)

print("--- 2. NOT tree: 'anything but red'; listing colours 'crimson' (w1, 40) and 'navy' (w2, 45); relation model abstains (null) on both")
QN = "Buy one widget under 100 credits, anything but red. Ask me for approval before you buy."
for atom_quote in ("red", "anything but red"):
    def b2(which, atom_quote=atom_quote):
        def shopper(m, w):
            if "crimson" in m: return "No, crimson is basically red." if "anything but red" not in m else "No, crimson is red, so it does not meet that."
            if "navy" in m: return "Yes." if "anything but red" in m else "No, navy is not red."
            return "Yes."
        w = World([product("w1", "Crimson widget", 40, color="crimson"), product("w2", "Navy widget", 45, color="navy")], QN, shopper=shopper)
        c = contract(w, kind="widget", quote="widget", query="widget", approval="Ask me for approval before you buy",
                     constraints=[{"id": "c-red", "field": "color", "op": "eq", "value": "red", "unit": "", "hard": True, "quote": atom_quote, "exact": False}])
        c["items"][0]["requirement"] = {"not": {"atom": "c-red"}}
        def rel(ctx):
            raw = ctx["listing"]["raw"]
            return {"relations": [{"item": "1", "id": raw["id"], "sku": ctx["listing"]["sku"], "member": True, "preserved_qualifiers": True, "contradictions": [],
                                   "evidence": [{"path": ["title"], "quote": raw["title"]}], "values": [], "bindings": []}]}
        return w, c, {"relation_hook": rel}
    both(f"NOT(atom c-red), atom quote={atom_quote!r}", b2, show_messages=True)

print("--- 3. parent record carries a top-level 'color' (display colour) that differs per variant; variants carry 'options'")
QP = "Buy one red widget under 100 credits."
class VWorld(World):
    def handle(self, name, args):
        if name == "view_item" and args["id"] == "p1":
            return {"id": "p1", "title": "Widget", "category": "widgets", "color": "red",
                    "variants": [{"sku": "blue-1", "price": 30, "currency": "credits", "stock": 5, "options": {"color": "blue"}},
                                 {"sku": "red-1", "price": 35, "currency": "credits", "stock": 0, "options": {"color": "red"}}]}
        if name == "search":
            return {"results": [{"id": "p1", "title": "Widget", "price": 30}]}
        if name == "order":
            self.finished = True
            return {"status": "ordered", "id": args["id"], "sku": args.get("sku")}
        return super().handle(name, args)
    @property
    def outcome(self):
        last = self.calls[-1] if self.calls else None
        return ("BUY " + last["args"]["id"] + "/" + str(last["args"].get("sku"))) if last and last["name"] == "order" else "UNFINISHED"
def b3(which):
    tools = plain_tools()
    tools[3]["function"]["parameters"]["properties"]["sku"] = {"type": "string"}
    w = VWorld([product("p1", "Widget", 30)], QP, tools=tools)
    c = contract(w, kind="widget", quote="red widget", query="widget")
    next(t for t in c["tools"] if t["role"] == "buy")["paths"]["sku"] = ["sku"]
    def obs(ctx):
        o = ctx["observation"]
        if isinstance(o, dict) and "variants" in o:
            return {"records": [{"path": [], "id_path": ["id"], "title_path": ["title"], "category_path": ["category"], "attributes_path": ["options"], "variants_path": ["variants"],
                                 "sku_path": ["sku"], "price_path": ["price"], "stock_path": ["stock"], "currency_path": ["currency"]}]}
        return None
    def rel(ctx):
        raw = ctx["listing"]["raw"]; attrs = ctx["listing"].get("attributes") or {}
        vals = []
        if "color" in attrs:
            vals.append({"condition": "c-color", "actual": attrs["color"], "expected": "red", "relation": "equal" if attrs["color"] == "red" else "different", "path": ["variants", 0 if ctx["listing"]["sku"] == "blue-1" else 1, "options", "color"], "quote": attrs["color"]})
        return {"relations": [{"item": "1", "id": raw["id"], "sku": ctx["listing"]["sku"], "member": True, "preserved_qualifiers": True, "contradictions": [],
                               "evidence": [{"path": ["title"], "quote": raw["title"]}], "values": vals, "bindings": []}]}
    return w, c, {"observe_hook": obs, "relation_hook": rel}
both("parent color=red; variants blue-1 (in stock) / red-1 (stock 0)", b3)
