"""Probe 3: free-text value answers after a colour question; negative 'keep red, not blue'."""
import re
from harness import *

agent = load()
PRODUCTS = [product("w1", "Red widget", 45, color="red"), product("w2", "Blue widget", 50, color="blue")]


def colour_reply_model(quote_mode="sentence"):
    def hook(context):
        text = context["reply"]
        question = context["question"]
        if question.get("propositions") == ["observed_property"]:
            match = re.search(r"\b(blue|red)\b", text, re.I)
            if match:
                quote = text if quote_mode == "sentence" else match.group(0)
                return {"answers": [], "changes": [{"target": question["target"], "action": "replace", "field": question["field"],
                                                     "op": "eq", "value": match.group(1).lower(), "unit": "", "hard": True, "quote": quote}],
                        "conditions": [], "no_preference": False}
        return None
    return hook


def shopper_factory(colour_answer):
    def shopper(message, world):
        if "observed property color" in message:
            return colour_answer
        return "Yes."
    return shopper


for answer in ["Blue, please.", "I'd prefer blue if possible.", "Blue please, but keep it under budget.", "Blue would be great, thanks."]:
    for quote_mode in ("sentence", "word"):
        world = World(PRODUCTS, "Buy one widget under 100 credits.", shopper=shopper_factory(answer))
        compiled = contract(world, kind="widget", quote="widget", constraints=[], query="widget")
        result = run(agent, world, compiled, reply_hook=colour_reply_model(quote_mode))
        print(f"answer={answer!r:45} quote={quote_mode:8} -> {result['outcome']:10} msgs={result['messages']}")

# Negative: request says red; sloppy extraction proposes switching to blue from 'keep red, not blue'.
def sloppy(context):
    text = context["reply"]
    if "keep red, not blue" in text.casefold():
        return {"answers": [{"id": context["question"]["id"], "answer": True, "quote": text}],
                "changes": [{"target": "c-color", "action": "replace", "value": "blue", "unit": "", "quote": text}],
                "conditions": [], "no_preference": False}
    return None
replies = ["Yes, but keep red, not blue.", "No, keep red.", "Yes."]
def scripted(message, world):
    return replies.pop(0) if replies else "Yes."
world = World(PRODUCTS, "Buy one red widget under 100 credits. Ask me for approval before you buy.", shopper=scripted)
compiled = contract(world, approval="Ask me for approval before you buy")
result = run(agent, world, compiled, reply_hook=sloppy)
show("negative: 'Yes, but keep red, not blue.' then recovery 'No, keep red.'", result)

# Ideal model on the same negative (no change emitted); 'but' still makes it conditional.
replies2 = ["Yes, but keep red, not blue.", "Yes.", "Yes."]
def scripted2(message, world):
    return replies2.pop(0) if replies2 else "Yes."
world = World(PRODUCTS, "Buy one red widget under 100 credits. Ask me for approval before you buy.", shopper=scripted2)
compiled = contract(world, approval="Ask me for approval before you buy")
result = run(agent, world, compiled)
show("negative, ideal model (no change emitted)", result)
