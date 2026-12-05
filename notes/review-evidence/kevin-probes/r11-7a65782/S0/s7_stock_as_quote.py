"""TF6 inspect_stock ('Check the CURRENT stock and price ... verify before ordering') mapped to role quote."""
import copy
from harness import World, ScriptedModel, tf6_contract, run

class StockObserve(ScriptedModel):
    def output(self, payload, context):
        out = super().output(payload, context)
        o = context.get("observation")
        if "observation" in context and isinstance(o, dict) and set(o) >= {"price", "in_stock", "sku"} and "variants" not in o:
            # a single-variant price/stock read: record binding only (no cart lines exist to cite)
            out = {"records": [{"path": [], "id_path": ["product_id"], "sku_path": ["sku"], "price_path": ["price"], "currency_path": ["currency"], "stock_path": ["in_stock"], "title_path": ["title"]}], "events": []}
        return out

for role in [None, "quote", "detail"]:
    w = World(); c = tf6_contract(w)
    if role:
        c["tools"].append({"name": "inspect_stock", "role": role, "args": {}, "paths": {"id": ["product_id"], "sku": ["sku"]}})
    r = run(w, StockObserve(w, c))
    print(f"inspect_stock role={role}: outcome={r.outcome} used={r.steps} calls={r.calls} blocked={sorted(set(b for b in r.blocked if b))}")
