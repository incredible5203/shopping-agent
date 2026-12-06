"""All 7 distinct live shopper indifference replies (raw/mind feedback, verbatim) to an observed-property question,
honest ideal reply labels (no_preference true, minimal clauses, owner+speech indifference). Goal cola_single with money_unit ''
(so the unit gate does not mask the reply gate). Control: 'No preference.'"""
import sys
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-single")
import lib16, live16, goals16
from lib16 import A, MP
LIVE = ["I'll leave that open, because honestly any option suits me.", "I'm open on that, so pick from whatever's on the shelf.",
        "Ja, anything works on that front; I'm not casting a lead.", "Any of them will do for me, since I'm just here to tick the box.",
        "Pick whichever you like, I won't be fussed.", "No opinion from me on that one, shame; I'm happy with whatever turns up.",
        "Nothing in particular comes to mind, so surprise me.", "No preference."]
import re
def reply(ctx):
    r = ctx["reply"]; q = ctx["question"]
    if q.get("propositions") == ["observed_property"] or "withdraw" in str(q.get("message", "")).lower():
        parts = [p.strip() for p in re.split(r"[;,.!]", r) if p.strip()]
        return {"answers": [], "changes": [], "conditions": [], "no_preference": True, "conditions_accounted": True,
                "source_clauses": [{"quote": p, "kind": "no_preference", "targets": [q["id"]], "owner": {"question_id": q["id"], "role": "response"},
                                    "speech": {"question_id": q["id"], "role": "indifference", "value": None, "referent": "asked_field", "residual": []}} for p in parts]}
    return None
tally = {}
for text in LIVE:
    row = []
    for slot in ("S0", "S1", "S0prev", "S1prev"):
        g = goals16.ALL["cola_single"](unit="")
        w = live16.LiveWorld(g["query"], g["products"]); base = w.default_shopper
        w.shopper = lambda t, base=base, text=text: base(t) if base(t).startswith("Yes") else text
        m = live16.LiveModel(w, g["contract"], g["conditions"], g["kind"], reply=reply)
        with MP():
            r = live16.run(w, m, A[slot])
        ok = r.outcome == "BUY p-c1x1"
        tally[slot] = tally.get(slot, 0) + (ok and text != "No preference.")
        row.append(f"{slot}:{'B' if ok else '-'}{r.steps}/m{len(r.messages)}")
    print("  ".join(f"{x:13}" for x in row), " ", text)
print("live wordings finishing (of 7):", tally)
