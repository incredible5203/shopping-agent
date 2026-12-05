"""CONTROL (round-15 review): identical to r15_s1_heldout_replies.py except that the request sentence "Total of 3 messages from your side, no more." reads "3 messages in total from your side, no more.". v11 single refuses to compile the original sentence; this control measures reply handling behind it.
R15-S1: round-15 held-out corpus (heldout15.py) on S0 v11 / S1 v9. Derived from r10_s1_heldout_replies.
R10-S1: round-10 held-out corpus (heldout10.py) on S0 v6 / S1 v4. Same world, modes and shopper as R8-S4:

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

Q = "Buy one red widget under 100 credits. Ask me for approval before you buy. 3 messages in total from your side, no more."
P = lambda: [product("w1", "Red widget", 85, color="red"), product("w2", "Red widget mini", 70, color="red"), product("w3", "Blue widget", 60, color="blue")]

# reply -> (answer, [(clause, kind)])  kind: answer | neutral | condition
import sys as _sys, os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import heldout15 as H10
A = {r: (True, c) for r, c in H10.APPROVE}
B = {r: (True, c) for r, c in H10.CONDITION}
C = {r: (False, c) for r, c in H10.REJECT}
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


for mode in ("legacy", "ideal", "mislabel"):
    print(f"=== mode {mode}")
    for reply in A:
        case("A", reply, mode)
    for reply in B:
        case("B", reply, mode)
    for reply in C:
        case("C", reply, mode)
