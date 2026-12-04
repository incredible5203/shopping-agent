"""Probe 14: any 'id' key in the opening observation becomes a product to inspect."""
from harness import *
agent = load("single_probe_14")
class OpeningWorld(World):
    def episode(self):
        value = super().episode()
        value["environment"]["policy_view"]["opening"] = {"welcome": "Hi!", "store": {"id": "store-7", "name": "Widget World"}}
        return value
world = OpeningWorld([product("w1", "Red widget", 45)], "Buy one red widget under 100 credits.")
result = run(agent, world, contract(world))
print("opening with a store id ->", result["outcome"], result["calls"], result["episode"])
