"""S0-K6 generalization: empty-cart read without cost; model emits the new cart_identity with a verbatim description quote."""
import sys
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r11-7a65782/S0")
import lib
from harness import World, ScriptedModel, tf6_contract, run
A = lib.agents()
class IdentityModel(ScriptedModel):
    emit = True
    def output(self, payload, context):
        out = super().output(payload, context)
        o = context.get("observation")
        if self.emit and "observation" in context and isinstance(o, dict) and o.get("cart") == []:
            desc = next(t["function"]["description"] for t in self.world.tools if t["function"]["name"] == "inspect_cart")
            out["cart_identity"] = {"lines_path": ["cart"], "quote": desc.rstrip(".")}
        return out
DESCS = ["Inspect the current cart.", "View the current cart contents.", "Show the items currently in your cart.",
         "Return the contents of the cart.", "Inspect the cart.", "Read the shopper's current basket."]
for emit in (False, True):
    for d in DESCS:
        w = World()
        next(t for t in w.tools if t["function"]["name"] == "inspect_cart")["function"]["description"] = d
        m = IdentityModel(w, tf6_contract(w), empty_cart_cost=False); m.emit = emit
        with lib.MP():
            r = run(w, m, A["S0"])
        print(f"S0 cart_identity={'yes' if emit else 'no '} desc={d!r:42} {r.outcome:30} steps={r.steps} blocked={sorted(set(b for b in r.blocked if b))}")
