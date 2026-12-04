"""Probe 12: cart world -- add_to_cart(id, quantity) + checkout() with no arguments."""
import copy
from harness import *

agent = load()
QUERY = "Buy one red widget under 100 credits."


class CartWorld(World):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.cart = []

    def handle(self, name, args):
        if name == "add_to_cart":
            self.cart.append({"id": args["id"], "quantity": args["quantity"]})
            return {"cart": copy.deepcopy(self.cart)}
        if name == "checkout":
            self.finished = True
            return {"status": "ordered", "lines": copy.deepcopy(self.cart)}
        return super().handle(name, args)

    @property
    def outcome(self):
        last = self.calls[-1] if self.calls else None
        if last and last["name"] == "checkout":
            return "BUY " + ",".join(row["id"] for row in self.cart)
        return super().outcome


tools = plain_tools()[:3] + [
    tool("add_to_cart", "Add an item to the cart.", {"id": {"type": "string"}, "quantity": {"type": "integer", "minimum": 1}}, ["id", "quantity"]),
    tool("checkout", "Purchase everything in the cart. Ends the episode.", {}, []),
]
world = CartWorld([product("w1", "Red widget", 45)], QUERY, tools=tools)
compiled = contract(world)
compiled["tools"] = [row for row in compiled["tools"] if row["role"] in {"search", "detail", "message"}] + [
    {"name": "add_to_cart", "role": "cart_add", "args": {}, "selectors": {}, "paths": {"id": ["id"], "quantity": ["quantity"]}},
    {"name": "checkout", "role": "buy", "args": {}, "selectors": {}, "paths": {}},
]
result = run(agent, world, compiled)
show("cart world: add_to_cart + checkout()", result)
