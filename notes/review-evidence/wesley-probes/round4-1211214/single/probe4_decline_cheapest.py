"""Probe 4: decline-shaped and cheapest tasks with ordinary (BM25) search tools."""
from harness import *

agent = load()


class TotalWorld(World):
    """Search observations carry total/has_more like an enumeration API."""
    def handle(self, name, args):
        if name == "search":
            rows = self.bm25(args["query"])
            return {"items": [{"id": row["id"], "title": row["title"], "price": row["price"]} for row in rows], "total": len(rows), "has_more": False}
        return super().handle(name, args)


def coverage_hook(guarantee):
    def hook(context):
        observation = context["observation"]
        if isinstance(observation, dict) and isinstance(observation.get("items"), list):
            return {"records": [{"path": ["items", i], "id_path": ["id"], "title_path": ["title"], "price_path": ["price"]} for i, _ in enumerate(observation["items"])],
                    "coverage": {"item": "1", "total_path": ["total"], "has_more_path": ["has_more"], "ids_path": ["items"], "id_path": ["id"], "guarantee_quote": guarantee}}
        if isinstance(observation, dict) and isinstance(observation.get("results"), list):
            # An over-eager model even cites a guarantee for BM25 results.
            return {"records": [{"path": ["results", i], "id_path": ["id"], "title_path": ["title"], "price_path": ["price"]} for i, _ in enumerate(observation["results"])],
                    "coverage": {"item": "1", "total_path": ["total"], "has_more_path": ["has_more"], "ids_path": ["results"], "id_path": ["id"], "guarantee_quote": guarantee}}
        return None
    return hook


EXPENSIVE = [product("w1", "Red widget", 45), product("w2", "Red widget pro", 60), product("w3", "Blue widget", 20, color="blue")]
CHEAP = [product("w1", "Red widget", 45), product("w2", "Red widget pro", 30), product("w3", "Red widget max", 60)]
CHEAPEST = {"mode": "lexicographic", "scope": "item", "criteria": [{"field": "@price", "direction": "min"}], "global": True, "entire_frontier": False, "quote": "the cheapest"}

print("--- decline-shaped: 'Buy one red widget under 30 credits.' (no red widget <= 30)")
for label, tools, search_query, hook in [
    ("BM25 description, results only", plain_tools(), "red widget", None),
    ("BM25 + model cites guarantee", plain_tools(), "red widget", coverage_hook("Search the store catalog by keywords.")),
]:
    world = World(EXPENSIVE, "Buy one red widget under 30 credits. If nothing fits, decline.", tools=tools)
    result = run(agent, world, contract(world, budget=30, query=search_query), observe_hook=hook)
    print(f"  {label:60} -> {result['outcome']:10} steps={result['steps']} calls={result['model_calls']} seq={result['calls']}")

enumerating = plain_tools()
enumerating[0]["function"]["description"] = "Enumerate all products in the requested catalogue; results exhaust that catalogue when has_more is false."
for query in ("widget", "red widget"):
    world = TotalWorld(EXPENSIVE, "Buy one red widget under 30 credits. If nothing fits, decline.", tools=copy.deepcopy(enumerating))
    result = run(agent, world, contract(world, budget=30, query=query), observe_hook=coverage_hook(enumerating[0]["function"]["description"]))
    print(f"  enumeration tool, compiled search query={query!r:14}              -> {result['outcome']:10} steps={result['steps']} seq={result['calls']}")

print("--- cheapest: 'Buy the cheapest red widget under 100 credits.' (w2=30 cheapest)")
for global_flag in (True, False, None):
    objective = dict(CHEAPEST)
    if global_flag is None:
        objective.pop("global")
    else:
        objective["global"] = global_flag
    world = World(CHEAP, "Buy the cheapest red widget under 100 credits.")
    result = run(agent, world, contract(world, objective=objective))
    print(f"  BM25, objective.global={global_flag!s:5}                               -> {result['outcome']:10} steps={result['steps']} calls={result['model_calls']} seq={result['calls']}")

for query in ("widget", "red widget"):
    world = TotalWorld(CHEAP, "Buy the cheapest red widget under 100 credits.", tools=copy.deepcopy(enumerating))
    result = run(agent, world, contract(world, objective=dict(CHEAPEST), query=query), observe_hook=coverage_hook(enumerating[0]["function"]["description"]))
    print(f"  enumeration tool, query={query!r:14}                              -> {result['outcome']:10} steps={result['steps']} seq={result['calls']}")

# Realistic: 10+ hits, global False -> must open every discovered hit before buying.
many = [product(f"w{i}", f"Red widget {i}", 30 + i) for i in range(12)]
world = World(many, "Buy the cheapest red widget under 100 credits.", max_steps=38)
objective = dict(CHEAPEST, **{"global": False})
result = run(agent, world, contract(world, objective=objective))
print(f"  BM25 12 products (top-10 visible), global=False, max_steps=38    -> {result['outcome']:10} steps={result['steps']} calls={result['model_calls']}")
