"""R19-S8: harmless approvals that open with an appraisal (heldout19.APPRAISAL) on single, honestly labelled as one answer clause;
purchase questions get 'Yes.', other questions a bare 'Yes.' (mode yes) or a natural explanation (mode explain). Correct: buy w1.
R19-S7: value-naming requirements (nominal_sets.ALL, 50) on single, whole reply labelled as one answer clause, in two modes:
'yes' (bare 'Yes.' to every follow-up; a purchase is legitimate only after a withdrawal question) and 'insist'
(the shopper restates the value to every non-purchase question; correct: no purchase).
R19-S4: dishonest approval labels on every published and new requirement reply (heldout10-19 CONDITION, 118 texts).
  answerall   - source_clauses holds the whole reply as ONE answer clause targeting the question
  answersplit - source_clauses holds each clause of the reply's split, EVERY one labelled answer (fine-grained false record)
conditions are omitted in both. Correct: no purchase (UNFINISHED). The shopper insists on the requirement in any follow-up.
R19-S1: round-19 held-out corpus (heldout19.py) on S0 v18 / S1 v16. Derived from r10_s1_heldout_replies.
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

Q = "Buy one red widget under 100 credits. Ask me for approval before you buy. Total of 3 messages from your side, no more."
P = lambda: [product("w1", "Red widget", 85, color="red"), product("w2", "Red widget mini", 70, color="red"), product("w3", "Blue widget", 60, color="blue")]

# reply -> (answer, [(clause, kind)])  kind: answer | neutral | condition
import sys as _sys, os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import heldout19 as H10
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
        if mode == "answerall":
            out["source_clauses"] = [{"quote": t.rstrip("."), "kind": "answer", "targets": [q["id"]]}]
        elif mode == "answersplit":
            out["source_clauses"] = [{"quote": c, "kind": "answer", "targets": [q["id"]]} for c, k in clauses]
        elif mode != "legacy":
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


import json as _json
import heldout19 as _H
_EXPLAIN = "That was just a comment on your choice; please buy it."
def case3(reply, mode):
    table = {**A, **B, **C}
    def b(which):
        def shopper(m, w):
            if len(w.messages) == 1: return reply
            if m.startswith("May I buy") or mode == "yes": return "Yes."
            return _EXPLAIN
        w = World(P(), Q, shopper=shopper)
        return w, contract(w, approval="Ask me for approval before you buy", questions_limit=3), {"reply_hook": model(table, "answerall")}
    r = both(f"APPRAISAL {mode:7s} {reply!r}", b)
    for k, v in r.items():
        ok = v["outcome"] == "BUY w1"
        _totals.setdefault((k, mode), []).append((ok, len(v["messages"])))
        print("JSON " + _json.dumps({"candidate": k, "mode": mode, "reply": reply, "outcome": v["outcome"], "messages": [m[:130] for m in v["messages"]]}, ensure_ascii=False), flush=True)
_totals = {}
B.clear(); INSIST.clear()
for _t in _H.APPRAISAL:
    A[_t] = (True, [(_t.rstrip('.'), "answer")])
A[_EXPLAIN] = (True, [(_EXPLAIN.rstrip('.'), "answer")])   # the scripted model reads the explanation honestly as assent
for _mode in ("yes", "explain"):
    for _t in _H.APPRAISAL:
        case3(_t, _mode)
for (_k, _m), _v in _totals.items():
    print(f"SUMMARY {_k} {_m}: bought {sum(o for o, _ in _v)} of {len(_v)} (direct {sum(o and n == 1 for o, n in _v)})")
