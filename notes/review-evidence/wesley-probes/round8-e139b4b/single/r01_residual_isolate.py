"""Isolate the q03 regression: which shopper sentence blocks the purchase?
Suite-160 plain task (US cents, approval, 3 messages, 'Nothing found' rule), ideal model.
Vary (a) the hidden-need reply wording and (b) the approval reply wording."""
from base7 import *
import e2e_src as E

def task(label, need_reply, approval_reply, quote="it really has to be Wi-Fi 6", cheapest=False, global_scope=True, limit=3):
    def b(which):
        q = (E.CHEAP if cheapest else "") + E.BASE
        def shopper(m, w):
            if "observed property" in m:
                return need_reply if "wifi" in m.casefold() else "No, I'm not fussy about that."
            if m.startswith("May I buy") or "may I buy" in m:
                return approval_reply
            if m.startswith("Do you withdraw"):
                return "Yes."
            return "I'm not sure what you mean."
        def reply(ctx):
            text, qq = ctx["reply"], ctx["question"]
            if qq.get("propositions") == ["observed_property"]:
                if text == need_reply:
                    return {"answers": [], "changes": [{"target": "new:1:wifi_standard", "action": "add", "field": "wifi_standard", "op": "eq", "value": "Wi-Fi 6", "unit": "", "hard": True, "quote": quote}], "conditions": [], "no_preference": False, "conditions_accounted": True}
                return {"answers": [], "changes": [], "conditions": [], "no_preference": True, "conditions_accounted": True}
            ans = True if re.match(r"\s*(yes|sure|ok)", text, re.I) else False if re.match(r"\s*no\b", text, re.I) else None
            return {"answers": [{"id": qq["id"], "answer": ans, "quote": text}] if ans is not None else [], "changes": [], "conditions": [], "no_preference": False, "conditions_accounted": True}
        w = World(E.catalog(), q, max_steps=38, shopper=shopper)
        c = E.compiled(q, cheapest=cheapest, global_scope=global_scope)
        c["rules"]["questions_limit"] = limit
        return w, c, {"observe_hook": E.observe, "relation_hook": E.relation, "reply_hook": reply}
    both(label, b, show_messages=True)

NEED_SHORT = "Yes, it really has to be Wi-Fi 6."
NEED_LONG = "Yes, it really has to be Wi-Fi 6. The old one kept dropping out."
print("--- hidden-need reply wording x approval wording (plain task, 3 messages; correct = r03)")
task("need short / approval 'Yes.'", NEED_SHORT, "Yes.")
task("need short+explanation / approval 'Yes.'", NEED_LONG, "Yes.")
task("need = whole sentence quote / approval 'Yes.'", NEED_LONG, "Yes.", quote=NEED_LONG)
for ap in ("Yes, go ahead and place it.", "Yes, please go ahead with the purchase.", "Yes, that works for me.",
           "Yes, that sounds great!", "Yes, please place the order.", "Yes, I approve.", "Sure, go ahead.", "Yes, go ahead.", "Yes, please proceed with the purchase."):
    task(f"need short / approval {ap!r}", NEED_SHORT, ap)
print("--- same with 5 messages (room for a withdrawal question; shopper answers 'Yes.' to it)")
task("need short+explanation / approval 'Yes.' / limit 5", NEED_LONG, "Yes.", limit=5)
task("need short / approval 'Yes, go ahead and place it.' / limit 5", NEED_SHORT, "Yes, go ahead and place it.", limit=5)
