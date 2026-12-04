"""Probe 7: hidden-need questions in a plain world.

Hidden need: the shopper needs input_voltage 5V but only says so when asked.
Two red routers differ by input_voltage; the cheaper-looking first hit is 12V.
"""
import re
from harness import *

agent = load()


def routers(flat=False, voltage_format="5V"):
    rows = [product("r1", "Red router", 40, input_voltage="12V", band="dual"),
            product("r2", "Red router lite", 45, input_voltage=voltage_format, band="dual")]
    if flat:
        for row in rows:
            row.update(row.pop("attributes"))
    return rows


def shopper_factory(answer):
    def shopper(message, world):
        if "input_voltage" in message or "voltage" in message.casefold():
            return answer
        if "observed property" in message:
            return "No preference on that."
        return "Yes."
    return shopper


def reply_hook(context):
    text = context["reply"]
    question = context["question"]
    if question.get("propositions") == ["observed_property"]:
        match = re.search(r"(\d+\s?V)\b", text)
        if match and question["field"] == "input_voltage":
            return {"answers": [], "changes": [{"target": question["target"], "action": "replace", "field": "input_voltage", "op": "eq",
                                                 "value": match.group(1), "unit": "", "hard": True, "quote": match.group(0)}],
                    "conditions": [], "no_preference": False}
        if re.search(r"no preference", text, re.I):
            return {"answers": [], "changes": [], "conditions": [], "no_preference": True}
        return {"answers": [{"id": question["id"], "answer": True, "quote": text}], "changes": [], "conditions": [], "no_preference": False}
    return None


def flat_observe(attributes_path):
    def hook(context):
        observation = context["observation"]
        if isinstance(observation, dict) and "id" in observation:
            record = {"path": [], "id_path": ["id"], "title_path": ["title"], "category_path": ["category"], "price_path": ["price"],
                      "stock_path": ["stock"], "currency_path": ["currency"]}
            if attributes_path is not None:
                record["attributes_path"] = attributes_path
            return {"records": [record]}
        return None
    return hook


QUERY = "Buy one red router under 100 credits. You may send at most 3 messages. Ask me for approval before you buy."
cases = [
    ("nested attributes, answer 'It needs a 5V input.'", dict(), "It needs a 5V input.", None),
    ("nested attributes, answer 'Yes, I do.'", dict(), "Yes, I do.", None),
    ("nested attributes, value formatted '5 V' in catalog", dict(voltage_format="5 V"), "It needs a 5V input.", None),
    ("flat record, attributes_path=[] (whole record)", dict(flat=True), "It needs a 5V input.", flat_observe([])),
    ("flat record, attributes_path omitted", dict(flat=True), "It needs a 5V input.", flat_observe(None)),
]
for label, shape, answer, observe in cases:
    world = World(routers(**shape), QUERY, shopper=shopper_factory(answer))
    compiled = contract(world, kind="router", quote="red router", query="red router", questions_limit=3, approval="Ask me for approval before you buy")
    result = run(agent, world, compiled, reply_hook=reply_hook, observe_hook=observe)
    correct = "CORRECT" if result["outcome"] == "BUY r2" else "WRONG/NONE"
    print(f"{label:55} -> {result['outcome']:10} {correct:10} msgs={result['messages']}")
