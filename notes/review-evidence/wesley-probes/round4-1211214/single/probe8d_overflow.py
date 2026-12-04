"""Probe 8d: decimal.Overflow (ArithmeticError) is not in run_episode's except tuple."""
from harness import *
agent = load("single_probe_8d")
world = World([product("w1", "Red widget", "9.9e999999", stock=5), product("w2", "Red widget pro", 50)], "Buy two red widgets under 100 credits.")
compiled = contract(world)
compiled["items"][0]["quantity"] = 2
model = Model(world, compiled)
agent.ProxyClient = lambda **kwargs: model
try:
    agent.run_episode(world.episode(), telemetry=[])
    print("returned normally; outcome", world.outcome)
except Exception as caught:
    print("EXCEPTION escaped run_episode/agent_main:", type(caught).__name__, [c.__name__ for c in type(caught).__mro__[:4]])
