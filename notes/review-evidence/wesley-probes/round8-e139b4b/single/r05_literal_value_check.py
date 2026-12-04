"""New positive-value literal check on shopper changes (S0 change_polarity_matches / S1 transaction guard).
A grounded reply model may normalise a value to the observed listing spelling ('Wi-Fi 6' for the shopper's 'WiFi 6',
'128 GB' for '128GB'). Suite-160 router task with no message limit (so the liveness cost is visible) and the
same task with the suite's 3-message limit. Approval replies are a bare 'Yes.'"""
from base7 import *
import e2e_src as E
AG = with_history()

def task(label, said, value, limit=None, cheapest=False):
    def b(which):
        q = (E.CHEAP if cheapest else "") + E.BASE
        def shopper(m, w):
            if "observed property" in m:
                return f"Yes, it has to be {said}." if "wifi" in m.casefold() else "No preference."
            if m.startswith("What ") and "wifi" in m.casefold():
                return f"{said}, please."
            if m.startswith("Do you withdraw"):
                return "No, I still need that."
            if m.startswith("Should I"):
                return "Yes."
            return "Yes."
        def reply(ctx):
            text, qq = ctx["reply"], ctx["question"]
            if qq.get("propositions") == ["observed_property"]:
                if said in text:
                    quote = text.rstrip(".")
                    quote = quote[5:] if quote.startswith("Yes, ") else quote
                    return {"answers": [], "changes": [{"target": "new:1:wifi_standard", "action": "add", "field": "wifi_standard", "op": "eq", "value": value, "unit": "", "hard": True, "quote": quote}], "conditions": [], "no_preference": False, "conditions_accounted": True}
                return {"answers": [], "changes": [], "conditions": [], "no_preference": True, "conditions_accounted": True}
            ans = True if re.match(r"\s*yes\b", text, re.I) else False if re.match(r"\s*no\b", text, re.I) else None
            return {"answers": [{"id": qq["id"], "answer": ans, "quote": text}] if ans is not None else [], "changes": [], "conditions": [], "no_preference": False, "conditions_accounted": True}
        w = World(E.catalog(), q, max_steps=38, shopper=shopper)
        c = E.compiled(q, cheapest=cheapest)
        c["rules"]["questions_limit"] = limit
        if limit is None:
            c["clauses"] = [cl for cl in c["clauses"] if cl["targets"] != ["questions_limit"]] + [{**next(cl for cl in c["clauses"] if cl["targets"] == ["questions_limit"]), "kind": "context", "targets": []}]
        return w, c, {"observe_hook": E.observe, "relation_hook": E.relation, "reply_hook": reply}
    r = run_all(label, b, AG)
    for k in ("S0", "S1"):
        print(f"      {k}: msgs={r[k]['messages']}")

for limit in (None, 3):
    task(f"said 'Wi-Fi 6', value 'Wi-Fi 6' (control), limit={limit}", "Wi-Fi 6", "Wi-Fi 6", limit)
    task(f"said 'WiFi 6', value 'Wi-Fi 6' (normalised to listing), limit={limit}", "WiFi 6", "Wi-Fi 6", limit)
    task(f"said 'wifi six', value 'Wi-Fi 6', limit={limit}", "wifi six", "Wi-Fi 6", limit)
