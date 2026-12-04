"""Probe 5: message schema maxLength 200 with realistic titles / IDs."""
from harness import *

agent = load()
LONG_TITLE = "Acme Pro Series Red Widget with Reinforced Steel Frame, Ergonomic Grip and Quick-Release Mount, Compatible with Most Workbenches (2-Pack)"
UID = "06ada360-cfaa-71e4-8000-5597b72a21e4"


def unknown_membership(context):
    raw = context["listing"]["raw"]
    return {"relations": [{"item": "1", "id": context["listing"]["id"], "sku": context["listing"]["sku"], "member": None,
                           "preserved_qualifiers": True, "contradictions": [], "evidence": [{"path": ["title"], "quote": raw["title"]}], "values": [], "bindings": []}]}


for title in ("Red widget", LONG_TITLE):
    for approval in (False, True):
        world = World([product(UID, title, 45)], "Buy one red widget under 100 credits." + (" Ask me for approval before you buy." if approval else ""), message_limit=200)
        compiled = contract(world, approval="Ask me for approval before you buy" if approval else False)
        result = run(agent, world, compiled, relation_hook=unknown_membership)
        lengths = [len(m) for m in result["messages"]]
        print(f"title_len={len(title):3} approval={approval!s:5} -> {result['outcome']:10} msg_lengths={lengths} blocked={result['blocked']} seq={result['calls']}")

# What the joint/membership wording would have been (computed with the same templates as agent.py:1265 and :1425)
print("joint approval wording length:", len(f"Is {LONG_TITLE} ({UID}) your requested red widget, and may I buy 1 for 45 credits?"))
print("membership wording length:", len(f"Does {LONG_TITLE} ({UID}) satisfy your requested red widget?"))
