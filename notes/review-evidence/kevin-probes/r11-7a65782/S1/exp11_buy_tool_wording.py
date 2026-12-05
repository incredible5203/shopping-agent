"""Unfamiliar-but-reasonable buy-tool wording. commit() (L3265-3271) needs a quantity
path, or 'one/single' wording without 'not/multiple/up to', or 'order|purchase ... cart'."""
from common import *
def make(desc_buy, rename=None, nocart=False):
    world = RecordedTF6World("normal")
    for t in world.tools:
        f = t["function"]
        if f["name"] == "place_test_order":
            f["description"] = desc_buy
        if rename and f["name"] in rename:
            f["description"] = rename[f["name"]]
    if nocart:
        world.tools = [t for t in world.tools if t["function"]["name"] not in {"add_to_cart", "remove_from_cart", "inspect_cart"}]
        orig = world.handle
        def handle(name, args):
            if name == "place_test_order":
                world.cart = [{"product_id": args["product_id"], "sku": args["sku"], "price_at_add": 459}]
            return orig(name, args)
        world.handle = handle
    return world
cases = [
  ("TF6 original", "Place the order for a variant in the cart. Ends the session. When the shopper asked for a reason, include structured justification claims grounded in viewed facts.", None, False),
  ("cart world, 'basket' wording", "Check out the basket and place the order. Ends the session.", {"add_to_cart": "Add a specific variant to the basket.", "inspect_cart": "Inspect the current basket.", "remove_from_cart": "Remove a variant from the basket."}, False),
  ("cart world, mentions 'not'", "Place the order for the variant in the cart. Ends the session. Do not call before checking stock.", None, False),
  ("no cart tools, direct buy", "Purchase a product variant. Ends the session.", None, True),
  ("no cart tools, 'one unit'", "Purchase one unit of a product variant. Ends the session.", None, True),
]
for label, desc, rename, nocart in cases:
    world = make(desc, rename, nocart)
    def patch(proxy, nocart=nocart):
        orig = proxy.output
        def output(payload):
            value = orig(payload)
            ctx = json.loads(payload["messages"][-1]["content"])
            if nocart and "query" in ctx and "tools" in ctx:
                value["tools"] = [t for t in value["tools"] if t["role"] not in {"cart_add", "cart_remove", "cart_view"}]
            return value
        proxy.output = output
    try:
        w, proxy, events = run_tf6("normal", world=world, patch_proxy=patch)
        summary(label, w, proxy, events)
    except AssertionError as caught:
        print(label, "-> fixture assertion:", str(caught)[:200])
