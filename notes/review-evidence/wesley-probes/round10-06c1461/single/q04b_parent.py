"""Parent top-level field vs variant: TF6-like variants carry 'options' only; the parent row has color='red' (its display colour).
No invariant/shared declaration exists in the tool description."""
from base7 import *
QP = "Buy one red widget under 100 credits."
class VWorld(World):
    def handle(self, name, args):
        if name == "view_item" and args["id"] == "p1":
            return {"id": "p1", "title": "Widget", "category": "widgets", "color": "red",
                    "variants": [{"sku": "blue-1", "price": 30, "currency": "credits", "stock": 5, "options": "blue"},
                                 {"sku": "red-1", "price": 35, "currency": "credits", "stock": 0, "options": "red"}]}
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
            return {"records": [{"path": [], "id_path": ["id"], "title_path": ["title"], "category_path": ["category"], "attributes_path": [], "variants_path": ["variants"],
                                 "sku_path": ["sku"], "price_path": ["price"], "stock_path": ["stock"], "currency_path": ["currency"]}]}
        return None
    def rel(ctx):   # ideal relation: membership only; abstains on colour values (they live in 'options')
        raw = ctx["listing"]["raw"]
        return {"relations": [{"item": "1", "id": raw["id"], "sku": ctx["listing"]["sku"], "member": True, "preserved_qualifiers": True, "contradictions": [],
                               "evidence": [{"path": ["title"], "quote": raw["title"]}], "values": [], "bindings": []}]}
    return w, c, {"observe_hook": obs, "relation_hook": rel}
both("parent color=red (display); in-stock variant blue-1 options='blue'; red-1 stock 0", b3)
