"""Probe 2: free-text budget revision mid-episode and negative controls."""
from harness import *

agent = load()
QUERY = "Buy one red widget under 100 credits. Ask me for approval before you buy."
PRODUCTS = [product("w1", "Red widget classic", 90), product("w2", "Red widget mini", 80)]


def scripted(replies):
    replies = list(replies)
    def shopper(message, world):
        return replies.pop(0) if replies else "Yes."
    return shopper


def run_case(label, replies, *, limit=None, reply_hook=None, products=PRODUCTS):
    world = World(products, QUERY, shopper=scripted(replies))
    compiled = contract(world, approval="Ask me for approval before you buy", questions_limit=limit)
    result = run(agent, world, compiled, reply_hook=reply_hook)
    machine_budget = None
    show(label, result)
    return result


# A: ideal model applies a clean revision.
run_case("A revision 'Actually my budget is now 80 credits.' then Yes.", ["Actually my budget is now 80 credits.", "Yes."])
# A2: same with questions_limit 2 (exactly enough for approval + reapproval)
run_case("A2 same, questions_limit=2", ["Actually my budget is now 80 credits.", "Yes."], limit=2)
# A3: only the 90-credit item exists -> must not buy it after the revision.
run_case("A3 only 90-credit item; revision to 80", ["Actually my budget is now 80 credits.", "Yes."], products=[PRODUCTS[0]])


# B: negative control with an ideal model (no change emitted).
run_case("B ideal model: 'Yes, go ahead. Do not lower my budget to 80.'", ["Yes, go ahead. Do not lower my budget to 80."])


# C: a model that (wrongly) proposes the negated change; FSM must reject it and recover.
def sloppy(context):
    text = context["reply"]
    if "Do not lower my budget to 80" in text:
        return {"answers": [{"id": context["question"]["id"], "answer": True, "quote": text}],
                "changes": [{"target": "budget", "action": "replace", "value": 80, "unit": "credits", "quote": "Do not lower my budget to 80"}],
                "conditions": [], "no_preference": False}
    return None
run_case("C sloppy change on negated text; recovery answered 'No, keep it at 100.' ", ["Yes, go ahead. Do not lower my budget to 80.", "No, keep it at 100.", "Yes."], reply_hook=sloppy)


# D: unit-less revision; an extraction that leaves unit empty (shopper omitted it).
def unitless(context):
    text = context["reply"]
    if "budget is now 80" in text:
        return {"answers": [], "changes": [{"target": "budget", "action": "replace", "value": 80, "unit": "", "quote": "Actually my budget is now 80."}],
                "conditions": [], "no_preference": False}
    return None
run_case("D unit-less revision 'Actually my budget is now 80.' then Yes to recovery, Yes to approval", ["Actually my budget is now 80.", "Yes.", "Yes."], reply_hook=unitless)
