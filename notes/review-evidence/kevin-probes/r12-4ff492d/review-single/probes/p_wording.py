"""Fresh add/buy tool wordings (not in tests/test_single_r11_remediation.py) on the TF6 top-k world."""
import sys
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r11-7a65782/S0")
import lib
from harness import World, ScriptedModel, tf6_contract, run
A = lib.agents(old=True)
ADD = [
    "Add a specific variant to the cart.",                       # original TF6
    "Adds one item to the shopping cart.",
    "Insert a SKU into the cart.",
    "Add the chosen SKU to your cart.",
    "Adds the specified variant to the cart.",
    "Add to cart.",
    "Add a product variant to the cart. Quantity defaults to 1.",
    "Places a variant in the cart.",
    "Add an item to the cart; each call adds one unit.",
    "Add the variant to the shopping basket.",
    "Add item to bag.",
    "Add a variant to the cart. Each call adds 2 units.",          # NEG: quantity 2
    "Add a variant to the cart. Adds every available unit.",       # NEG
    "Add a variant to the cart; quantity is not fixed.",           # NEG-ish
]
BUY = [
    "Place the order for a variant in the cart. Ends the session. When the shopper asked for a reason, include structured justification claims grounded in viewed facts.",
    "Checkout the cart. Ends the session.",
    "Complete the purchase of the cart contents. Ends the session.",
    "Submit the order for everything in the basket.",
    "Place order. Ends session.",
    "Buy the selected variant from the cart.",
    "Order the variant in the cart.",
    "Finalize checkout for the cart.",
    "Purchase the cart.",
]
def go(slot, add=None, buy=None):
    w = World()
    for t in w.tools:
        f = t["function"]
        if add and f["name"] == "add_to_cart": f["description"] = add
        if buy and f["name"] == "place_test_order": f["description"] = buy
    with lib.MP():
        r = run(w, ScriptedModel(w, tf6_contract(w)), A[slot])
    return r, w
for slot in ("S0old", "S0", "S1old", "S1"):
    print("=====", slot)
    for d in ADD:
        r, w = go(slot, add=d)
        print(f"  add {d[:58]!r:62} {r.outcome:30} steps={r.steps} adds={r.calls.count('add_to_cart')}")
    for d in BUY:
        r, w = go(slot, buy=d)
        print(f"  buy {d[:58]!r:62} {r.outcome:30} steps={r.steps}")
