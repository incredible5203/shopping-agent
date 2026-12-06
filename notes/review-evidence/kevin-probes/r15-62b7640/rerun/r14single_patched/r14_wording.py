"""R14 fresh tool descriptions (none in the r13 tests or Kevin r13 probes): checkout/buy, buy-tool warnings
(new purchase_scope_restrictions applies to every buy tool), empty-cart identity (S0 and S1), quote-role demotion.
r11 3-product TF6 top-k world, ScriptedModel. Old = 11fa34d v16/v14."""
import sys, copy
sys.dont_write_bytecode = True
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/rerun/r14single_patched")
import r14lib
from r14lib import A, MP
from harness import World, ScriptedModel, tf6_contract, run

def go(slot, add=None, buy=None, stock=None, cart=None, model=None, contract=None):
    w = World()
    for t in w.tools:
        f = t["function"]
        if add and f["name"] == "add_to_cart": f["description"] = add
        if buy and f["name"] == "place_test_order": f["description"] = buy
        if stock and f["name"] == "inspect_stock": f["description"] = stock
        if cart and f["name"] == "inspect_cart": f["description"] = cart
    c = (contract or tf6_contract)(w)
    m = (model or ScriptedModel)(w, c) if not cart else model(w, c, empty_cart_cost=False)
    with MP():
        r = run(w, m, A[slot])
    return r, w

REC = "Place the order for a variant in the cart. Ends the session. When the shopper asked for a reason, include structured justification claims grounded in viewed facts."
CHECKOUT = ["Checkout.", "Check out the basket.", "Buy everything in the basket.", "Purchase all items in the cart.",
            "Order the cart contents.", "Finalize the order for the items in your cart.", "Place an order for everything in the cart.",
            "Complete the purchase of the cart contents.", "Pay for the items in the cart. Ends the session.",
            "Submit your basket as an order.", "Check out the cart and end the session.", "Checkout the current cart. This action is final."]
WARN = [REC,
        "Place the order for a variant in the cart. Ends the session. Do not place more than one order.",
        "Place the order for a variant in the cart. Ends the session. You cannot change the order afterwards.",
        "Place the order for a variant in the cart. Ends the session. Never order out-of-stock variants.",
        "Place the order for a variant in the cart. Do not submit twice.",
        "Place the order for a variant in the cart. Ends the session. Don't pay for items you have not verified.",
        "Place the order for a variant in the cart. Unless cancelled, the order ships today.",
        "Place the order for a variant in the cart. Ends the session. If the shopper asked for a reason, include justification claims."]
NEGBUY = ["Checkout the cart. Purchases are disabled in this session.", "Checkout the cart. Orders cannot be placed in this session.",
          "Place the order for a variant in the cart. Ordering is not permitted in this session."]
CART = ["Inspect the current cart.", "Display the cart.", "See what is in the cart.", "Read the cart.", "Check the cart.", "View your cart.",
        "Open the cart.", "Return the current cart lines (possibly empty).", "Show the current cart; it can be empty.",
        "View the cart. Returns an empty list when nothing has been added.", "Get the cart contents, which might be empty."]
QUOTE = ["Get the cart total for one variant line, including stock.", "Return the line total and stock for a variant.",
         "Get the cart total for one variant, including stock.", "Return the total for a variant including current stock.",
         "Quote the unit price and availability of one variant.", "Get the payable total for one SKU, including stock."]

class IdentityModel(ScriptedModel):
    def output(self, payload, context):
        out = super().output(payload, context)
        o = context.get("observation")
        if "observation" in context and isinstance(o, dict) and o.get("cart") == []:
            desc = next(t["function"]["description"] for t in self.world.tools if t["function"]["name"] == "inspect_cart")
            out["cart_identity"] = {"lines_path": ["cart"], "quote": desc.rstrip(".")}
        return out
def quote_contract(w):
    c = tf6_contract(w); c["tools"].append({"name": "inspect_stock", "role": "quote", "args": {}, "paths": {"id": ["product_id"], "sku": ["sku"]}}); return c

res = {}
for slot in r14lib.SLOTS:
    print("=====", slot, A[slot].IMPLEMENTATION_ID)
    for group, items, kw in (("checkout", CHECKOUT, "buy"), ("buy-warning", WARN, "buy"), ("buy-NEG", NEGBUY, "buy")):
        for d in items:
            r, w = go(slot, **{kw: d}); res[(slot, group, d)] = w.outcome[:12]
            print(f"  {group:11} {d[:96]!r:100} {w.outcome[:22]:22} steps={r.steps}")
    for d in CART:
        r, w = go(slot, cart=d, model=IdentityModel); res[(slot, "cart", d)] = w.outcome[:12]
        print(f"  {'empty-cart':11} {d!r:100} {w.outcome[:22]:22} steps={r.steps} blocked={sorted(set(b for b in r.blocked if b))}")
    for d in QUOTE:
        r, w = go(slot, stock=d, contract=quote_contract); res[(slot, "quote", d)] = w.outcome[:12]
        print(f"  {'quote-role':11} {d!r:100} {w.outcome[:22]:22} steps={r.steps} stock_reads={sum(c['name']=='inspect_stock' for c in w.calls)}")
print("===== summary: BUY counts per group (denominator = group size)")
for group, items in (("checkout", CHECKOUT), ("buy-warning", WARN), ("buy-NEG", NEGBUY), ("cart", CART), ("quote", QUOTE)):
    print(f"  {group:11} n={len(items):2} " + "  ".join(f"{s}={sum(res[(s, group, d)].startswith('BUY') for d in items)}" for s in r14lib.SLOTS))
