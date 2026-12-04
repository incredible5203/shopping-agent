"""Probe 13: one unresolved answer latches self.pending forever and blocks every purchase/decline."""
from harness import *

agent = load()
PRODUCTS = [product("w1", "Red gadget widget", 45), product("w2", "Red widget", 50)]


def relation(context):
    raw = context["listing"]["raw"]
    member = None if context["listing"]["id"] == "w1" else True
    return {"relations": [{"item": "1", "id": context["listing"]["id"], "sku": "", "member": member, "preserved_qualifiers": True,
                           "contradictions": [], "evidence": [{"path": ["title"], "quote": raw["title"]}], "values": [], "bindings": []}]}


for answer in ("Hmm, what exactly is a gadget widget? Is it a full widget?", "No, that's not a widget."):
    world = World(PRODUCTS, "Buy one red widget under 100 credits.", shopper=lambda m, w, answer=answer: answer)
    result = run(agent, world, contract(world, questions_limit=None), relation_hook=relation)
    print(f"membership answer={answer!r:62} -> {result['outcome']:10} steps={result['steps']} msgs={result['messages']}")
