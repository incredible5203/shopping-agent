"""Sound decline (complete enumeration, all over budget) when the decline tool REQUIRES a reason string."""
from base7 import *
class Enum(World):
    def handle(self, name, args):
        if name == "search":
            rows = self.bm25(args["query"])
            return {"items": [{"id": r["id"], "title": r["title"], "price": r["price"]} for r in rows], "total": len(rows), "has_more": False}
        return super().handle(name, args)
def obs(ctx):
    o = ctx["observation"]
    if isinstance(o, dict) and "items" in o and "total" in o:
        return {"records": [{"path": ["items", i], "id_path": ["id"], "title_path": ["title"], "price_path": ["price"]} for i, _ in enumerate(o["items"])],
                "coverage": {"item": "1", "total_path": ["total"], "has_more_path": ["has_more"], "ids_path": ["items"], "id_path": ["id"], "guarantee_quote": "Returns all matching products"}}
    return None
Q = "Buy one red widget; I can spend 30 credits, not a cent over. Nothing found? Just say so, and don't offer a substitute."
for reason in (False, True):
    def b(which, reason=reason):
        tools = plain_tools(decline_reason=reason); tools[0]["function"]["description"] = "Search the catalog. Returns all matching products, with total and has_more."
        w = Enum([product("w1", "Red widget", 45), product("w2", "Red widget deluxe", 60)], Q, tools=tools)
        c = contract(w, budget=30, query="widget")
        return w, c, {"observe_hook": obs}
    both(f"complete enumeration, all over budget, decline requires reason={reason}", b)
