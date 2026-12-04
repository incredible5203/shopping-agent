"""Approval replies and free-text revisions. Ideal reply model; scripted Mistral-like shopper."""
from base7 import *
Q = "Buy one red widget under 100 credits. Ask me for approval before you buy."
P = lambda: [product("w1", "Red widget", 85, color="red"), product("w2", "Red widget mini", 70, color="red"), product("w3", "Blue widget", 60, color="blue")]
def scripted(replies):
    it = iter(replies)
    return lambda m, w: next(it, "Yes.")
def ideal(table):
    """table: reply text -> dict(answer=bool|None, changes=[...], conditions=[...])"""
    def hook(ctx):
        t = ctx["reply"]; spec = table.get(t)
        if spec is None: return None
        out = {"answers": [{"id": ctx["question"]["id"], "answer": spec["answer"], "quote": t}] if spec.get("answer") is not None else [],
               "changes": spec.get("changes", []), "conditions": spec.get("conditions", []), "no_preference": False}
        if ctx.get("verify_conditions"):
            out["conditions_accounted"] = not spec.get("conditions")
        return out
    return hook
cases = [
  ("'Yes.'", ["Yes."], {}),
  ("'Yes, that's the one I want.'", ["Yes, that's the one I want."], {"Yes, that's the one I want.": {"answer": True}}),
  ("'Not a problem, go ahead'", ["Not a problem, go ahead"], {"Not a problem, go ahead": {"answer": True}}),
  ("'Sure, but could you hurry?' (harmless but)", ["Sure, but could you hurry?"], {"Sure, but could you hurry?": {"answer": True}}),
  ("'Yes, but only if it ships by Friday.' -> 'No, Friday is a must.'", ["Yes, but only if it ships by Friday.", "No, Friday is a must.", "No, Friday is a must.", "No, Friday is a must."],
       {"Yes, but only if it ships by Friday.": {"answer": None, "conditions": ["only if it ships by Friday"]}, "No, Friday is a must.": {"answer": False}}),
  ("'No.' then 'Yes.' for the next candidate", ["No.", "Yes."], {}),
  ("'Which colour is it exactly?' then 'Yes.'", ["Which colour is it exactly?", "Yes."], {"Which colour is it exactly?": {"answer": None}}),
  ("budget cut: 'Actually, my budget is now 80 credits.'", ["Actually, my budget is now 80 credits.", "Yes."],
       {"Actually, my budget is now 80 credits.": {"answer": None, "changes": [{"target": "budget", "action": "replace", "value": 80, "unit": "credits", "quote": "my budget is now 80 credits"}]}}),
  ("'Blue, please.' (replace c-color -> blue)", ["Blue, please.", "Yes."],
       {"Blue, please.": {"answer": None, "changes": [{"target": "c-color", "action": "replace", "value": "blue", "unit": "", "quote": "Blue, please."}]}}),
  ("'Keep red, not blue. Go ahead.' (model emits change to blue)", ["Keep red, not blue. Go ahead.", "Yes."],
       {"Keep red, not blue. Go ahead.": {"answer": True, "changes": [{"target": "c-color", "action": "replace", "value": "blue", "unit": "", "quote": "not blue"}]}}),
]
for label, replies, table in cases:
    def b(which, replies=replies, table=table):
        w = World(P(), Q, shopper=scripted(replies))
        return w, contract(w, approval="Ask me for approval before you buy"), {"reply_hook": ideal(table)}
    both(label, b, show_messages=True)
