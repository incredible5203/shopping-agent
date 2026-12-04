"""Probe 1: plain named-kind purchase with free-text replies, approval, question limits."""
from harness import *

agent = load()
QUERY = "Buy one red widget under 100 credits."
PRODUCTS = [
    product("w1", "Red widget", 45, material="steel"),
    product("w2", "Blue widget", 40, color="blue", material="plastic"),
    product("w3", "Red widget deluxe", 90, material="aluminium"),
]


def shopper_factory(approval_reply):
    def shopper(message, world):
        if "requirement for the observed property" in message:
            return "No particular preference."
        return approval_reply
    return shopper


for approval in (False, True):
    for limit in (None, 1):
        for reply in ("Yes.", "Yes, that's the one I want.", "Not a problem, go ahead"):
            if not approval and reply != "Yes.":
                continue
            query = QUERY + (" Ask me for approval before you buy." if approval else "") + (" You may send at most 1 message." if limit == 1 else "")
            world = World(PRODUCTS, query, shopper=shopper_factory(reply))
            compiled = contract(world, approval="Ask me for approval before you buy" if approval else False, questions_limit=limit)
            result = run(agent, world, compiled)
            show(f"approval={approval} limit={limit} reply={reply!r}", result)

# Variant: approval message identity. With membership established by relation the
# compile-time text is sent verbatim; show what the shopper actually sees.
print("\n# the approval text the shopper received in the approval runs is the compile-time constant above")
