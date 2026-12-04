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
        if "does blue satisfy" in m or "satisfy your requirement" in m:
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


print("--- S1-3: cheapest global:false, no message limit, wifi asked; correct r07")
def b_s13(which):
    q = E.CHEAP + E.BASE
    def shopper(m, w):
        if "observed property" in m or m.startswith("What "):
            return "Yes, it has to be Wi-Fi 6." if "wifi" in m.casefold() else "No preference."
        return "Yes."
    def reply(ctx):
        text, qq = ctx["reply"], ctx["question"]
        if qq.get("propositions") == ["observed_property"]:
            if "Wi-Fi 6" in text:
                return {"answers": [], "changes": [{"target": "new:1:wifi_standard", "action": "add", "field": "wifi_standard", "op": "eq", "value": "Wi-Fi 6", "unit": "", "hard": True, "quote": "it has to be Wi-Fi 6"}], "conditions": [], "no_preference": False, "conditions_accounted": True}
            return {"answers": [], "changes": [], "conditions": [], "no_preference": True, "conditions_accounted": True}
        ans = True if text.startswith("Yes") else None
        return {"answers": [{"id": qq["id"], "answer": ans, "quote": text}] if ans else [], "changes": [], "conditions": [], "no_preference": False, "conditions_accounted": True}
    w = World(E.catalog(), q, max_steps=38, shopper=shopper)
    c = E.compiled(q, cheapest=True, global_scope=False)
    c["rules"]["questions_limit"] = None
    c["clauses"] = [cl if cl["targets"] != ["questions_limit"] else {**cl, "kind": "context", "targets": []} for cl in c["clauses"]]
    return w, c, {"observe_hook": E.observe, "relation_hook": E.relation, "reply_hook": reply}
run_all("S1-3 cheapest global:false, wifi asked", b_s13, AG, show_messages=True)

print("--- S1-10b: order tool described 'Buy 1 of the item.' without a quantity slot")
def b_one(which):
    tools = plain_tools()
    tools[3] = tool("order", "Buy 1 of the item for the shopper. Ends the episode.", {"id": {"type": "string"}}, ["id"])
    w = World([product("w1", "Red widget", 45)], "Buy one red widget under 100 credits.", tools=tools)
    c = contract(w)
    next(t for t in c["tools"] if t["role"] == "buy")["paths"] = {"id": ["id"]}
    return w, c, {}
run_all("S1-10b 'Buy 1 of the item.'", b_one, AG)
