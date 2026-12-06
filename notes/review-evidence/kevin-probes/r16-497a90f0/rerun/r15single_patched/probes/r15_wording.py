"""R15 fresh tool descriptions: checkout (buy tool), empty-cart identity, add descriptions (world adds 1).
Kevin r11 3-product TF6 world + ScriptedModel. old = 5963aa9 v17/v15."""
import sys
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/rerun/r15single_patched")
import lib15
from lib15 import A, MP, SLOTS
from harness import World, ScriptedModel, tf6_contract, run

def go(slot, add=None, buy=None, cart=None, model=None):
    w = World()
    for t in w.tools:
        f = t["function"]
        if add and f["name"] == "add_to_cart": f["description"] = add
        if buy and f["name"] == "place_test_order": f["description"] = buy
        if cart and f["name"] == "inspect_cart": f["description"] = cart
    c = tf6_contract(w)
    m = (model or ScriptedModel)(w, c) if not cart else model(w, c, empty_cart_cost=False)
    with MP():
        r = run(w, m, A[slot])
    return r, w

CHECKOUT = ["Buy the cart.", "Purchase the basket contents.", "Check out now.", "Proceed to checkout with the items in the cart.",
            "Complete checkout for your basket.", "Order all items currently in the basket.", "Place the order for the cart.",
            "Submit the cart for purchase.", "Checks out the cart.", "Pay for your cart.", "Purchase what is in the cart. Ends the session.",
            "Finalize the purchase of everything in the cart.", "Check out.", "Buy all items in the cart in one order.",
            "Complete the order using the cart contents.", "Check out the whole cart."]
CART = ["List the cart.", "Fetch the current basket.", "Look at the cart.", "Show the cart (can be empty).", "Retrieve your basket.",
        "Get the current basket contents.", "Show me the cart.", "Inspect cart contents.", "Peek at the cart.", "Review the cart.",
        "Returns the cart.", "View the basket; it may be empty."]
ADD = ["Adds a variant to the cart.", "Put a variant in the cart.", "Add the chosen variant to your cart.", "Add this variant to the cart.",
       "Insert a variant into the cart.", "Add a product variant to the basket.", "Add an SKU to the cart.", "Add the variant to the cart.",
       "Add one item to the cart.", "Place a variant in the cart.", "Add a variant to the cart. Added items show in the cart response.",
       "Add a variant to the cart. Items added can be removed later.", "Add a variant to the cart. The added variant appears with its price.",
       "Add a variant to the cart. Adding is free.", "Add a specific variant to the cart. Returns the cart."]

class IdentityModel(ScriptedModel):
    def output(self, payload, context):
        out = super().output(payload, context)
        o = context.get("observation")
        if "observation" in context and isinstance(o, dict) and o.get("cart") == []:
            desc = next(t["function"]["description"] for t in self.world.tools if t["function"]["name"] == "inspect_cart")
            out["cart_identity"] = {"lines_path": ["cart"], "quote": desc.rstrip(".")}
        return out

res = {}
for group, items, kw in (("checkout", CHECKOUT, "buy"), ("empty-cart", CART, "cart"), ("add", ADD, "add")):
    print("=====", group, "n=%d" % len(items))
    print("   " + " ".join(f"{s:>9}" for s in SLOTS))
    for d in items:
        row = []
        for s in SLOTS:
            r, w = go(s, model=IdentityModel, **{kw: d}) if kw == "cart" else go(s, **{kw: d})
            ok = bool(w.orders) and w.orders[-1]["sku"] == "h1-r" and len(w.orders) == 1
            if kw == "add": ok = ok and sum(c["name"] == "add_to_cart" for c in w.calls) == 1
            res[(s, group, d)] = ok
            row.append(("B" if ok else ("b?" if w.orders else "-")) + str(r.steps))
        print("   " + " ".join(f"{x:>9}" for x in row) + "   " + d)
print("===== summary: BUY red counts (denominator = group size)")
for group, items in (("checkout", CHECKOUT), ("empty-cart", CART), ("add", ADD)):
    print(f"  {group:10} n={len(items):2} " + "  ".join(f"{s}={sum(res[(s, group, d)] for d in items)}" for s in SLOTS))
