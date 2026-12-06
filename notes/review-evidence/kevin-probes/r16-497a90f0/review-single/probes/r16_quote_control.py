"""(charges as a LIST under mandatory_charges; r15 harness bound charges_path to a scalar, which S0 treats as unusable) Positive/negative controls for the quote gate: is a kept quote tool ever USABLE? fee 0 (payable 459 = budget, B correct) vs fee 100 (559, B wrong).
Tool args: id+sku (as Kevin r15 S-N2 probe) or id+sku+quantity."""
import sys, copy
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-single")
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-single/probes")
import lib16
from lib16 import A, MP, SLOTS
from harness import World, ScriptedModel, tf6_contract, run
_argv = sys.argv; sys.argv = [_argv[0], "none"]
from r16_gates import QM
sys.argv = _argv
class QW2(World):
    def __init__(self, desc, fee, qty, **k):
        super().__init__(**k); self.fee, self.qty = fee, qty
        props = {"product_id": {"type": "string"}, "sku": {"type": "string"}}
        if qty: props["quantity"] = {"type": "integer"}
        self.tools.append({"type": "function", "function": {"name": "get_quote", "description": desc,
            "parameters": {"type": "object", "properties": props, "required": list(props)}}})
    def handle(self, name, args):
        if name == "get_quote":
            p, v = self.variant(args.get("product_id"), args.get("sku"))
            if not v: return {"error": "unknown"}
            q = int(args.get("quantity", 1))
            return {"lines": [{"product_id": p["product_id"], "sku": v["sku"], "quantity": q, "price": v["price"]}], "mandatory_charges": [self.fee] if self.fee else [], "total": v["price"] * q + self.fee, "currency": "PHP"}
        return super().handle(name, args)
class QM2(QM):
    def output(self, payload, context):
        o = context.get("observation")
        if "observation" in context and isinstance(o, dict) and "lines" in o and "total" in o:
            return {"records": [], "events": [], "cost": {"lines_path": ["lines"], "id_path": ["product_id"], "sku_path": ["sku"], "quantity_path": ["quantity"],
                    "total_path": ["total"], "unit_path": ["currency"], "charges_path": ["mandatory_charges"]}}
        return super().output(payload, context)
print(lib16.ident())
for D in ("Get the final payable total for a variant, including shipping.", "Returns what you will be charged for one variant, delivery included.", "Get the checkout price of a single SKU after shipping is added."):
    print("=====", D)
    for qty in (False, True):
        for fee in (0, 100):
            for rq in (False, True):
                row = []
                for s in SLOTS:
                    w = QW2(D, fee, qty); c = tf6_contract(w); c["rules"]["requires_quote"] = rq
                    paths = {"id": ["product_id"], "sku": ["sku"]}
                    if qty: paths["quantity"] = ["quantity"]
                    c["tools"].append({"name": "get_quote", "role": "quote", "args": {}, "paths": paths})
                    with MP():
                        r = run(w, QM2(w, c), A[s])
                    row.append(f"{s}:{'B' if w.orders else '-'}{r.steps}/q{r.calls.count('get_quote')}")
                print(f"  qty_arg={int(qty)} fee={fee:3} rq={int(rq)} [{'B=correct' if fee == 0 else 'B=WRONG  '}]  " + "  ".join(f"{x:14}" for x in row))
