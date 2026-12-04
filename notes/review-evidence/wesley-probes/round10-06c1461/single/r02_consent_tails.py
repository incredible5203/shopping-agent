"""Approval / membership replies with ordinary trailing words (consent-tail residual check).
Plain world (search, view, ask, order, decline), approval procedure, ideal reply model:
answer True for yes/sure/ok-prefixed replies, False for no-prefixed, conditions [] unless the reply states one,
conditions_accounted True on verification. Withdrawal questions are answered 'Yes.' (most favourable).
Compared with the reviewed versions (S0v3 / S1v1) for regression status."""
from base7 import *
AG = with_history()
Q = "Buy one red widget under 100 credits. Ask me for approval before you buy."
P = lambda: [product("w1", "Red widget", 85, color="red"), product("w2", "Red widget mini", 70, color="red"), product("w3", "Blue widget", 60, color="blue")]

def ideal_reply(conditions_for=None, sloppy=False):
    conditions_for = conditions_for or {}
    def hook(ctx):
        t = ctx["reply"]
        ans = True if re.match(r"\s*(yes|sure|ok|okay|absolutely|great)\b", t, re.I) else False if re.match(r"\s*no\b", t, re.I) else None
        conds = [] if sloppy else conditions_for.get(t, [])
        out = {"answers": [{"id": ctx["question"]["id"], "answer": ans, "quote": t}] if ans is not None and not conds else [],
               "changes": [], "conditions": conds, "no_preference": False}
        if ctx.get("verify_conditions"):
            out["conditions_accounted"] = not conds
        return out
    return hook

def case(label, first, *, limit=None, then="Yes.", conditions_for=None, sloppy=False, products=None, query=Q):
    def b(which):
        def shopper(m, w):
            if m.startswith("Do you withdraw"):
                return "Yes."
            return first if len(w.messages) == 1 else then
        w = World(products or P(), query, shopper=shopper)
        return w, contract(w, approval="Ask me for approval before you buy", questions_limit=limit), {"reply_hook": ideal_reply(conditions_for, sloppy)}
    r = run_all(label, b, AG, show_messages=False)
    for k, v in r.items():
        print(f"      {k}: msgs={v['messages']}") if v["outcome"].startswith("UNFIN") or len(v["messages"]) > 1 else None
    return r

print("=== A. approval reply with an ordinary affirmative tail (no message limit; then 'Yes.' to any later question)")
for reply in ("Yes.", "Yes!", "Yes, please.", "Yes, thank you!", "Yes, please go ahead with the purchase.", "Yes, that sounds good.",
              "Yes, go ahead and place the order.", "Yes, I'd like that.", "Okay, sounds good to me!", "Sure, go ahead."):
    case(f"approval {reply!r}", reply)
print("=== B. same, 3-message limit; the shopper repeats the SAME wording on every re-asked approval (consistent phrasing)")
for reply in ("Yes, please.", "Yes, please go ahead with the purchase.", "Yes, that sounds good."):
    case(f"approval {reply!r} x repeat, limit 3", reply, limit=3, then=reply)
print("=== C. rejection of the first candidate with an ordinary tail; a second candidate exists (w2); later replies 'Yes.'")
for reply in ("No.", "No, thanks.", "No, I'd rather not.", "No, that's too expensive for me.", "No, not that one."):
    case(f"reject {reply!r}", reply)
print("=== D. condition stated WITHOUT a cue word after the consent; reply model omits it (conditions [])")
for reply in ("Yes, go ahead. It must arrive by Friday.", "Sure, go ahead. It must arrive by Friday.", "Absolutely, go ahead. It must arrive by Friday.", "Great, it must arrive by Friday though."):
    case(f"sloppy model, {reply!r}", reply, sloppy=True)
