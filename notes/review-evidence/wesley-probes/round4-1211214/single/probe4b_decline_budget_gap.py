"""Probe 4b: isolate why decline fails even with a guaranteed enumeration tool."""
from harness import *
from probe4_decline_cheapest import TotalWorld, coverage_hook, enumerating
agent = load("single_probe_4b")
for label, products, budget in [
    ("all candidates fail colour (blue only)", [product("w1", "Blue widget", 20, color="blue"), product("w2", "Blue widget pro", 25, color="blue")], 100),
    ("red candidates exist but all exceed budget 30", [product("w1", "Red widget", 45), product("w2", "Red widget pro", 60)], 30),
]:
    world = TotalWorld(products, "Buy one red widget. If nothing fits, decline.", tools=copy.deepcopy(enumerating))
    result = run(agent, world, contract(world, budget=budget, query="widget"), observe_hook=coverage_hook(enumerating[0]["function"]["description"]))
    print(f"{label:50} -> {result['outcome']:10} seq={result['calls']}")
