"""Probe 9: approval text never names the item; a shopper that needs to know what is proposed,
and a shopper who refuses the first proposal."""
import re
from harness import *

agent = load()
QUERY = "Buy one red widget under 100 credits. Ask me for approval before you buy."
PRODUCTS = [product("w1", "Red widget", 45, material="steel"), product("w2", "Red widget pro", 60, material="plastic")]


def identity_needed(message, world):
    if "observed property" in message:
        return "No preference."
    if re.search(r"w1|w2|Red widget", message):
        return "Yes, go ahead."
    return "Which item are you proposing? Please tell me the product and its price first."


for limit in (None, 3):
    world = World(PRODUCTS, QUERY, shopper=identity_needed)
    result = run(agent, world, contract(world, approval="Ask me for approval before you buy", questions_limit=limit))
    print(f"shopper needs identity, limit={limit}: {result['outcome']} steps={result['steps']} msgs={result['messages']}")


def refuses_w1(message, world):
    # A realistic simulator: refuses the first proposal and stays consistent.
    if "observed property" in message:
        return "No preference."
    return "No, I don't want that one."


world = World(PRODUCTS, QUERY, shopper=refuses_w1)
result = run(agent, world, contract(world, approval="Ask me for approval before you buy", questions_limit=None))
print(f"shopper refuses every approval: {result['outcome']} steps={result['steps']} questions={result['questions']} distinct_msgs={sorted(set(result['messages']))}")
