"""Probe 11: ordinary tool-shape / wording variants a race world may use."""
import copy
from harness import *

agent = load()
QUERY = "Buy one red widget under 100 credits. Ask me for approval before you buy."
PRODUCTS = [product("w1", "Red widget", 45)]


def compiled_for(world, *, buy_paths=None, detail=True):
    value = contract(world, approval="Ask me for approval before you buy")
    for row in value["tools"]:
        if row["role"] == "buy" and buy_paths is not None:
            row["paths"] = buy_paths
    if not detail:
        value["tools"] = [row for row in value["tools"] if row["role"] != "detail"]
    return value


def run_variant(label, tools, *, buy_paths=None, detail=True, world_cls=World):
    world = world_cls(PRODUCTS, QUERY, tools=tools, shopper=lambda m, w: "Yes.")
    result = run(agent, world, compiled_for(world, buy_paths=buy_paths, detail=detail))
    print(f"{label:72} -> {result['outcome']:10} seq={result['calls']} {result['episode']}")


# a) order tool takes only an id (like the public preflight world's 'order')
tools = plain_tools()
tools[3] = tool("order", "Order one of an item.", {"id": {"type": "string"}}, ["id"])
run_variant("a) order(id) without a quantity parameter", tools, buy_paths={"id": ["id"]})

# b) no separate detail tool; search returns full records
class FullSearch(World):
    def handle(self, name, args):
        if name == "search":
            return {"results": [copy.deepcopy(row) for row in self.bm25(args["query"])]}
        return super().handle(name, args)
tools = [row for row in plain_tools() if row["function"]["name"] != "view_item"]
run_variant("b) no detail tool, search returns full product records", tools, detail=False, world_cls=FullSearch)

# c) message tool wording without shopper/customer/user
for description in ("Send a message to the buyer and get their reply.", "Ask a clarifying question.", "Talk to the client."):
    tools = plain_tools()
    tools[2]["function"]["description"] = description
    run_variant(f"c) message tool described as {description!r}", tools)

# d) read tools whose descriptions mention buying
for index, description in ((0, "Search for products you can buy."), (1, "Get full details of a product before you purchase it."),
                           (2, "Ask the shopper a question before checkout.")):
    tools = plain_tools()
    tools[index]["function"]["description"] = description
    run_variant(f"d) {tools[index]['function']['name']} described as {description!r}", tools)
