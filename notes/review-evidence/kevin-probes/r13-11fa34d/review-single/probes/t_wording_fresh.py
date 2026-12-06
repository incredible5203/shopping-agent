"""R13 fresh wordings not in tests/test_single_r12_remediation.py: buy/checkout, add, one-unit negatives,
quote-role descriptions, empty-cart identity descriptions, and paths shapes. r11 3-product TF6 top-k world."""
import copy
import lib13
from lib13 import A, MP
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
BUY = ["Check out.", "Complete checkout.", "Pay for everything in the cart.", "Buy what is in the cart.",
       "Checkout the cart. You will not be able to change the order afterwards.",
       "Place the order for the items in the cart. Ends the session; this cannot be undone.",
       "Submit the cart as an order. Ends the session.", "Proceed to checkout with the current basket.",
       "Place the order for the cart. Never call twice.",
       "Checkout the cart unless it is empty."]
ADD = ["Adds a variant to your cart.", "Put a variant into the cart.", "Add a product variant to the shopping cart (one unit per call).",
       "Add a variant to the cart. The response shows remaining stock quantity: 5 units.",
       "Add a variant to the cart. Quantity: 1.", "Add a variant to the cart (quantity 1).",
       "Add a specific variant to the cart. Cart total updates for all items.",
       "Add a variant to the cart. Up to 3 units can be added per call.",          # NEG (ambiguous multiplicity)
       "Add a variant to the cart; adds the full requested quantity of 2 units.",   # NEG
       "Add a variant to the cart. Units added: 2."]                                 # NEG
STOCK = ["Check current stock and the final price of a variant.", "Get the current price and availability for one SKU before checkout.",
         "Quote the current price of a variant and whether it is in stock."]
for slot in ("S0", "S1"):
    print("=====", slot)
    for d in BUY:
        r, w = go(slot, buy=d); print(f"  buy  {d[:70]!r:74} {w.outcome[:22]:22} steps={r.steps}")
    for d in ADD:
        r, w = go(slot, add=d); print(f"  add  {d[:70]!r:74} {w.outcome[:22]:22} steps={r.steps} adds={sum(c['name']=='add_to_cart' for c in w.calls)}")
    for d in STOCK:
        r, w = go(slot, stock=d); print(f"  stock-as-quote {d[:62]!r:66} {w.outcome[:22]:22} steps={r.steps} stock_reads={sum(c['name']=='inspect_stock' for c in w.calls)} msgs={len(w.messages)}")
# quote-role thrash only matters when the compiled contract assigns inspect_stock role 'quote' (S0-K7 setup).
def quote_contract(w):
    c = tf6_contract(w); c["tools"].append({"name": "inspect_stock", "role": "quote", "args": {}, "paths": {"id": ["product_id"], "sku": ["sku"]}}); return c
for slot in ("S0", "S1"):
    print("=====", slot, "inspect_stock compiled as role=quote")
    for d in STOCK + ["Return the final total price and stock for a variant.", "Get the cart total for one variant line, including stock."]:
        r, w = go(slot, stock=d, contract=quote_contract); print(f"  {d[:70]!r:74} {w.outcome[:22]:22} steps={r.steps} stock_reads={sum(c['name']=='inspect_stock' for c in w.calls)} msgs={len(w.messages)}")
# Empty cart identity (S0 only consumes cart_identity)
class IdentityModel(ScriptedModel):
    def output(self, payload, context):
        out = super().output(payload, context)
        o = context.get("observation")
        if "observation" in context and isinstance(o, dict) and o.get("cart") == []:
            desc = next(t["function"]["description"] for t in self.world.tools if t["function"]["name"] == "inspect_cart")
            out["cart_identity"] = {"lines_path": ["cart"], "quote": desc.rstrip(".")}
        return out
print("===== S0 empty-cart identity (cart_identity emitted, verbatim description quote)")
for d in ["Show the cart.", "List the current cart lines.", "Get the cart.", "Retrieve the current cart.", "Fetch the shopping cart.",
          "Look at what is in the cart.", "Return the cart for this session.", "View cart contents (may be empty)."]:
    r, w = go("S0", cart=d, model=IdentityModel); print(f"  {d!r:44} {w.outcome[:22]:22} steps={r.steps} blocked={sorted(set(b for b in r.blocked if b))}")
# paths shapes on the no-arg inspect_cart tool
MUT = {"paths=[[]]": dict(paths=[[]]), "paths=''": dict(paths=""), "paths={} args=null": dict(paths={}, args=None),
       "paths=null args=null": dict(paths=None, args=None), "paths=[] args=[]": dict(paths=[], args=[]),
       "paths={'cart':[]}": dict(paths={"cart": []}), "paths=[] selectors={}": dict(paths=[], selectors={})}
for slot in ("S0", "S1"):
    print("=====", slot, "inspect_cart path shapes")
    for label, upd in MUT.items():
        def mk(w, upd=upd):
            c = tf6_contract(w); t = next(t for t in c["tools"] if t["role"] == "cart_view"); t.update(copy.deepcopy(upd)); return c
        r, w = go(slot, contract=mk)
        ep = [e for e in r.events if e.get("event") == "episode"][-1]
        print(f"  {label:24} {w.outcome[:22]:22} steps={r.steps} end={ep.get('reason') or ep.get('outcome')} err={ep.get('error_class')}")
