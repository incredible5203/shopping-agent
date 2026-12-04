"""Probe 8: robustness -- error observations, escapes, small max_steps, deadline, env transport."""
import itertools
from types import SimpleNamespace
from harness import *

agent = load()
QUERY = "Buy one red widget under 100 credits. Ask me for approval before you buy."
PRODUCTS = [product("w1", "Red widget", 45, material="steel"), product("w2", "Red widget pro", 60, material="plastic"),
            product("w3", "Red widget max", 70, material="wood"), product("w4", "Red widget mini", 30, material="glass")]


def base(products=PRODUCTS, **kw):
    world = World(products, QUERY, shopper=lambda m, w: "Yes." if "May I" in m else "No preference.", **kw)
    return world, contract(world, approval="Ask me for approval before you buy")


# a) one search hit cannot be opened (world returns an error observation)
class StaleHit(World):
    def handle(self, name, args):
        if name == "search":
            value = super().handle(name, args)
            value["results"].insert(0, {"id": "gone", "title": "Red widget (discontinued)", "price": 10})
            return value
        return super().handle(name, args)
world = StaleHit(PRODUCTS, QUERY, shopper=lambda m, w: "Yes.")
result = run(agent, world, contract(world, approval="Ask me for approval before you buy"))
print("a) stale search hit -> error observation:", result["outcome"], result["calls"], result["episode"])

# b) small max_steps
for steps in (6, 8, 12):
    world, compiled = base(max_steps=steps)
    result = run(agent, world, compiled)
    print(f"b) max_steps={steps:2}: {result['outcome']:8} steps={result['steps']} q={result['questions']} seq={result['calls']}")

# c) small max_steps where the first proposal is the 45-credit item but the shopper says no to it
for steps in (8, 12):
    replies = iter(["No, not that one.", "Yes."])
    world = World(PRODUCTS, QUERY, shopper=lambda m, w: next(replies, "Yes.") if "May I" in m else "No preference.", max_steps=steps)
    result = run(agent, world, contract(world, approval="Ask me for approval before you buy"))
    print(f"c) max_steps={steps:2} approval refused once: {result['outcome']:8} steps={result['steps']} msgs={result['messages']}")

# d) Decimal overflow from a huge price escapes agent_main
world = World([product("w1", "Red widget", "1e999999", stock=2), product("w2", "Red widget pro", 50)], QUERY.replace(" Ask me for approval before you buy.", ""))
compiled = contract(world)
compiled["items"][0]["quantity"] = 2
model = Model(world, compiled)
agent.ProxyClient = lambda **kwargs: model
try:
    agent.agent_main(world.episode())
    print("d) huge price: returned normally, outcome", world.outcome)
except Exception as caught:
    print("d) huge price: EXCEPTION escaped agent_main:", type(caught).__mro__[:3], caught)

# e) environment transport failing twice (e.g. 502 from proxy) on one step -> episode abandoned
class Flaky(Model):
    def post_verbose(self, path, *, json_data):
        if path == "/environment/call" and json_data["step"] == 3 and not getattr(self, "flaked", 0) >= 2:
            self.flaked = getattr(self, "flaked", 0)+1
            return SimpleNamespace(data=None, error={"kind": "upstream", "status": 502, "body": "bad gateway"})
        return super().post_verbose(path, json_data=json_data)
world, compiled = base()
model = Flaky(world, compiled)
agent.ProxyClient = lambda **kwargs: model
events = []
agent.run_episode(world.episode(), telemetry=events)
print("e) two 502s on step 3 ->", world.outcome, "steps", len(world.calls), [r for r in events if r.get("event") == "episode"])

# f) deadline: every model call takes 20 simulated seconds
clock = itertools.count(0)
fake = {"t": 0.0}
real_monotonic = agent.time.monotonic
class Slow(Model):
    def post(self, path, *, json_data):
        if path != "/environment/call":
            fake["t"] += 20
        return super().post(path, json_data=json_data)
agent.time.monotonic = lambda: fake["t"]
world, compiled = base()
model = Slow(world, compiled)
agent.ProxyClient = lambda **kwargs: model
events = []
agent.run_episode(world.episode(), telemetry=events)
agent.time.monotonic = real_monotonic
print(f"f) 20s per model call: outcome={world.outcome} model_calls={len(model.requests)} simulated_elapsed={fake['t']}s steps={len(world.calls)}")

# g) message tool over the shopper's stated limit is miscounted by the compiler (says 4, world allows 3)
class Limited(World):
    def handle(self, name, args):
        if name == "ask_shopper" and len(self.messages) >= 1:
            self.messages.append(args["message"])
            return {"error": "question budget exhausted"}
        return super().handle(name, args)
world = Limited(PRODUCTS[:2], QUERY, shopper=lambda m, w: "No preference.")
result = run(agent, world, contract(world, approval="Ask me for approval before you buy"))
print("g) message refused with error observation ->", result["outcome"], result["calls"], result["episode"])
