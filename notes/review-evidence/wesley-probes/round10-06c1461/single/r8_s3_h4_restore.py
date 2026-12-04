"""Status checks for previous findings not covered by q02-q12:
H4 restore ('I do need it red after all'); S1-3 new condition under cheapest global:false when the wifi question is
actually asked (no message limit); S1-10b 'Buy 1 of the item' one-unit wording."""
from base7 import *
import e2e_src as E
AG = with_history()

print("--- H4: withdraw colour, then restore it")
Q = "Buy one red widget under 100 credits. Ask me for approval before you buy."
def b_h4(which):
    def shopper(m, w):
        if m.startswith("May I buy") and "Red widget" in m and not getattr(w, "withdrew", False):
            w.withdrew = True
            return "Actually, the colour doesn't matter."
        if m.startswith("May I buy") and "Blue widget" in m:
            return "Wait, I do need it red after all."
        if "observed property" in m or m.startswith("What "):
            return "No preference."
        if "does blue satisfy" in m or "satisfy your requirement" in m or "blue counts as red" in m:  # R8: new question wording
            return "No."
        return "Yes."
    def reply(ctx):
        t = ctx["reply"]
        if t.startswith("Actually"):
            return {"answers": [], "changes": [{"target": "c-color", "action": "withdraw", "quote": "the colour doesn't matter"}], "conditions": [], "no_preference": False, "conditions_accounted": True}
        if t == "No preference.":
            return {"answers": [], "changes": [], "conditions": [], "no_preference": True, "conditions_accounted": True}
        if t.startswith("Wait"):
            return {"answers": [], "changes": [{"target": "c-color", "action": "replace", "value": "red", "unit": "", "quote": "I do need it red after all"}], "conditions": [], "no_preference": False, "conditions_accounted": True}
        return {"answers": [{"id": ctx["question"]["id"], "answer": t.startswith("Yes"), "quote": t}], "changes": [], "conditions": [], "no_preference": False, "conditions_accounted": True}
    w = World([product("w1", "Blue widget", 40, color="blue"), product("w2", "Red widget", 45, color="red")], Q, shopper=shopper)
    return w, contract(w, approval="Ask me for approval before you buy", query="widget"), {"reply_hook": reply}
run_all("H4 withdraw then 'Wait, I do need it red after all'", b_h4, AG, show_messages=True)


