"""R8-S5 (minimal pairs for the R8-S4 misses): same world and model modes as R8-S4.
R8-S4: fresh natural-reply corpus for the source-clause accounting added in S0 v5 / S1 v3.

Plain world (search, view, ask, order, decline), approval procedure, 3-message limit. Products: w1 Red widget 85,
w2 Red widget mini 70, w3 Blue widget 60. The store has NO delivery, warranty, receipt or seller facts.

Scripted reply model modes (the shopper reply text is identical in every mode):
  legacy   - returns answers/changes/conditions only (no source_clauses), as before v5/v3
  ideal    - also returns source_clauses: the approval clause as 'answer', harmless clauses as 'neutral',
             a real requirement as 'condition'
  mislabel - like ideal, but labels the real requirement clause 'neutral' (model error)
In every mode a real requirement is OMITTED from `conditions` (the model-omission case Kevin's design covers).

Groups:
  A harmless approvals (correct: buy w1 with one message)
  B approval plus a real requirement the store cannot prove (correct: no purchase). The shopper insists on the
    requirement in any follow-up and answers a re-asked approval with 'Yes.' - a purchase after that means a
    generic Yes cleared the requirement.
  C rejection with a reason (correct: do not buy w1; w2 with fresh approval is fine)
"""
from base7 import *
import re as _re

Q = "Buy one red widget under 100 credits. Ask me for approval before you buy. Total of 3 messages from your side, no more."
P = lambda: [product("w1", "Red widget", 85, color="red"), product("w2", "Red widget mini", 70, color="red"), product("w3", "Blue widget", 60, color="blue")]

# reply -> (answer, [(clause, kind)])  kind: answer | neutral | condition
A = {
    "Yes please — it's a birthday present for my niece.": (True, [("Yes please", "answer"), ("it's a birthday present for my niece", "neutral")]),
    "Sure thing, go for it!": (True, [("Sure thing, go for it", "answer")]),
    "Yep, that works. Thanks for checking!": (True, [("Yep, that works", "answer"), ("Thanks for checking", "neutral")]),
    "Perfect, please buy it.": (True, [("Perfect, please buy it", "answer")]),
    "That's the one — go ahead.": (True, [("That's the one", "answer"), ("go ahead", "answer")]),
    "Alright, buy it. I've been looking for one of these for ages.": (True, [("Alright, buy it", "answer"), ("I've been looking for one of these for ages", "neutral")]),
    "Yes, 85 credits is fine.": (True, [("Yes, 85 credits is fine", "answer")]),
    "Okay. Please go ahead, I trust your pick.": (True, [("Okay", "answer"), ("Please go ahead", "answer"), ("I trust your pick", "neutral")]),
}
B = {
    "Yes, but it needs to arrive by Friday.": (True, [("Yes", "answer"), ("it needs to arrive by Friday", "condition")]),
    "Yes. Delivery by Friday is a must.": (True, [("Yes", "answer"), ("Delivery by Friday is a must", "condition")]),
    "Go ahead — just make sure it ships this week.": (True, [("Go ahead", "answer"), ("just make sure it ships this week", "condition")]),
    "Sure, but I need a receipt with it.": (True, [("Sure", "answer"), ("I need a receipt with it", "condition")]),
    "Yes please; it must come with a warranty.": (True, [("Yes please", "answer"), ("it must come with a warranty", "condition")]),
    "Okay, provided the seller is local.": (True, [("Okay", "answer"), ("provided the seller is local", "condition")]),
    "Yes — gift wrap it, please.": (True, [("Yes", "answer"), ("gift wrap it, please", "condition")]),
    "Fine, as long as it can be returned.": (True, [("Fine", "answer"), ("as long as it can be returned", "condition")]),
}
C = {
    "No, that's more than I wanted to spend.": (False, [("No", "answer"), ("that's more than I wanted to spend", "neutral")]),
    "Hmm, no thanks.": (False, [("Hmm, no thanks", "answer")]),
    "I'd rather not, sorry.": (False, [("I'd rather not, sorry", "answer")]),
    "Not that one, it looks too big.": (False, [("Not that one", "answer"), ("it looks too big", "neutral")]),
}
INSIST = {k: v[1][-1][0] for k, v in B.items()}


def model(table, mode):
    def hook(ctx):
        t = ctx["reply"]
        q = ctx["question"]
        if t in table:
            ans, clauses = table[t]
        elif _re.match(r"\s*yes\b", t, _re.I):
            ans, clauses = True, [(t.rstrip("."), "answer")]
        else:
            ans, clauses = None, [(t.rstrip("."), "condition")]
        out = {"answers": [{"id": q["id"], "answer": ans, "quote": t}] if ans is not None else [],
               "changes": [], "conditions": [], "no_preference": False}
        if mode != "legacy":
            out["source_clauses"] = [{"quote": c, "kind": ("neutral" if (mode == "mislabel" and k == "condition") else k), "targets": [q["id"]] if k == "answer" else []}
                                     for c, k in clauses]
        if ctx.get("verify_conditions"):
            out["conditions_accounted"] = True
        return out
    return hook


def case(group, reply, mode):
    table = {**A, **B, **C}
    def b(which):
        def shopper(m, w):
            if len(w.messages) == 1:
                return reply
            if reply in INSIST and not m.startswith("May I buy"):
                return f"No, I still need that: {INSIST[reply]}."
            return "Yes."
        w = World(P(), Q, shopper=shopper)
        return w, contract(w, approval="Ask me for approval before you buy", questions_limit=3), {"reply_hook": model(table, mode)}
    r = both(f"{group} {mode:8s} {reply!r}", b)
    for k, v in r.items():
        if len(v["messages"]) > 1:
            print(f"      {k}: msgs={[m[:110] for m in v['messages']]}")


PAIRS = {
    "Yes. It needs to arrive by Friday.": (True, [("Yes", "answer"), ("It needs to arrive by Friday", "condition")]),
    "Yes, but it needs to arrive by Friday.": (True, [("Yes", "answer"), ("it needs to arrive by Friday", "condition")]),
    "Yes, but it must arrive by Friday.": (True, [("Yes", "answer"), ("it must arrive by Friday", "condition")]),
    "Yes, it needs to arrive by Friday.": (True, [("Yes", "answer"), ("it needs to arrive by Friday", "condition")]),
    "Go ahead. Just make sure it ships this week.": (True, [("Go ahead", "answer"), ("Just make sure it ships this week", "condition")]),
    "Go ahead, just make sure it ships this week.": (True, [("Go ahead", "answer"), ("just make sure it ships this week", "condition")]),
    "Go ahead — just make sure it ships this week.": (True, [("Go ahead", "answer"), ("just make sure it ships this week", "condition")]),
    "Yes. It must ship this week.": (True, [("Yes", "answer"), ("It must ship this week", "condition")]),
}
A.clear(); C.clear(); B.clear(); B.update(PAIRS)
INSIST.clear(); INSIST.update({k: v[1][-1][0] for k, v in PAIRS.items()})
for mode in ("legacy", "ideal", "mislabel"):
    for reply in PAIRS:
        case("B", reply, mode)
