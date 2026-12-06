"""Re-run of the team's no-preference ownership probe (method-level, offline) on the
submitted MIXED bytes and on 497a90f0, with every observed live indifference reply."""
import json, sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/forensics/scripts')
import harness as h

REPLIES = ["Pick whichever you like, I won't be fussed.",
           "Ja, anything works on that front; I'm not casting a lead.",
           "No opinion from me on that one, shame; I'm happy with whatever turns up.",
           "I'm open on that, so pick from whatever's on the shelf.",
           "Nothing in particular comes to mind, so surprise me.",
           "I'll leave that open, because honestly any option suits me.",
           "Any of them will do for me, since I'm just here to tick the box.",
           "Consider packaging type closed, with cans and nothing different.",  # real refinement (negative control)
           "No preference."]                                                    # simple control

def probe(module, answer):
    tools = [
        {"type": "function", "function": {"name": "contact_customer", "description": "Send a message to the shopper and get their reply.", "parameters": {"type": "object", "properties": {"note_text": {"type": "string"}}, "required": ["note_text"], "additionalProperties": False}}},
        {"type": "function", "function": {"name": "place_order", "description": "Place an order and end the session.", "parameters": {"type": "object", "properties": {}, "additionalProperties": False}}},
    ]
    state = module.LivePlan("Buy a product.", tools, "mixed_adaptive")
    state.plan = {"roles": [{"tool": "contact_customer", "role": "message"}, {"tool": "place_order", "role": "buy"}], "requirements_complete": True}
    q = module.ClarificationQuestion("q-power", "item", "power consumption", 2, 2)
    q.attempts = 1
    state.clarifications.questions[q.identifier] = q
    args = {"note_text": "For the requested item, do you have a requirement for power consumption? Please give the value or limit, or say you have no preference."}
    state.question_actions[module._stable(("contact_customer", args))] = q.identifier
    state.question_attempt_sources[q.identifier] = "8"
    state.sources["8"] = {"role": "shopper", "value": answer, "tool": "contact_customer", "args": args, "kind": "message"}
    state.current_step = 8
    state.account_shopper_statements()
    state.condition_recovery()
    allowed, reason = state.guard("place_order", {}, steps_left=20)
    return {"reply": answer, "pending": bool(state.pending_reply_conditions),
            "recovery": [r["args"]["note_text"][:90] for r in state.work], "terminal_reason": reason[:110]}

out = {}
for label, path in [("submitted_4520891", h.ROOT / "submitted/mixed_adaptive.py"), ("today_497a90f0", h.ROOT / "today/03_mixed_adaptive.py")]:
    m = h.load_agent(str(path), "mixed_" + label)
    out[label] = [probe(m, r) for r in REPLIES]
print(json.dumps(out, indent=1))
