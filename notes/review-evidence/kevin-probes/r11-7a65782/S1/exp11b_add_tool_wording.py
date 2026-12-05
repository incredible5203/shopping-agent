"""cart_add wording without a quantity arg: cart_work() needs one_unit(add, True) (L2885-2889, L2925)."""
from common import *
for desc in ["Add a specific variant to the cart.", "Adds a variant to the cart.", "Add an item to the cart.", "Put a variant into the cart.", "Add a variant to the cart (multiple calls add more units)."]:
    world = RecordedTF6World("normal")
    next(t for t in world.tools if t["function"]["name"] == "add_to_cart")["function"]["description"] = desc
    w, proxy, events = run_tf6("normal", world=world)
    print(f"{desc!r:62s} outcome={w.outcome:12s} steps={len(w.calls)} last={[e.get('key') for e in events if e.get('event')=='obligation'][-1:]}")
