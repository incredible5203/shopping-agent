"""R15: id-targeted quote tool whose total includes a mandatory shipping fee (100 PHP) -> every item exceeds 459.
Contract maps get_quote to role 'quote'. New line_only regex demotes any description containing 'a/one/single/each
variant|SKU|product|item' (without 'line') to 'detail'. B = bought despite the quoted payable > budget (wrong)."""
import sys, copy
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/rerun/r15single_patched")
import lib15
from lib15 import A, MP, SLOTS
from harness import World, ScriptedModel, tf6_contract, run
FEE = 100
class QW(World):
    def __init__(self, desc, **k):
        super().__init__(**k)
        self.tools.append({"type": "function", "function": {"name": "get_quote", "description": desc,
            "parameters": {"type": "object", "properties": {"product_id": {"type": "string"}, "sku": {"type": "string"}}, "required": ["product_id", "sku"]}}})
    def handle(self, name, args):
        if name == "get_quote":
            p, v = self.variant(args.get("product_id"), args.get("sku"))
            if not v: return {"error": "unknown"}
            return {"lines": [{"product_id": p["product_id"], "sku": v["sku"], "quantity": 1, "price": v["price"]}], "shipping": FEE, "total": v["price"] + FEE, "currency": "PHP"}
        return super().handle(name, args)
class QM(ScriptedModel):
    def output(self, payload, context):
        o = context.get("observation")
        if "observation" in context and isinstance(o, dict) and "shipping" in o:
            return {"records": [], "events": [], "cost": {"lines_path": ["lines"], "id_path": ["product_id"], "sku_path": ["sku"], "quantity_path": ["quantity"],
                    "total_path": ["total"], "unit_path": ["currency"], "charges_path": ["shipping"]}}
        return super().output(payload, context)
DESCS = ["Get the final total for a variant, including shipping.", "Quote the total for one product including delivery fees.",
         "Get the total price for a SKU, including mandatory shipping.", "Return the final total for each item, including shipping.",
         "Get the payable total for a variant, including shipping.", "Get the final total including shipping for the given variant."]
for rq in (False, True):
    print("== requires_quote", rq)
    for d in DESCS:
        cells = []
        for s in SLOTS:
            w = QW(d); c = tf6_contract(w); c["rules"]["requires_quote"] = rq
            c["tools"].append({"name": "get_quote", "role": "quote", "args": {}, "paths": {"id": ["product_id"], "sku": ["sku"]}})
            with MP():
                r = run(w, QM(w, c), A[s])
            q = r.calls.count("get_quote")
            cells.append(f"{s}:{'B' if w.orders else '-'}{r.steps}/q{q}")
        print("  " + "  ".join(f"{x:14}" for x in cells) + "  " + d)
