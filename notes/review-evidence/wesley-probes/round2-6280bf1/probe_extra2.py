import copy, sys, io, contextlib
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
with contextlib.redirect_stdout(io.StringIO()):
    import probe_new as P
for family in P.DIRS:
    B = P.load(family)
    # V6 with a correctly cased verbatim quote
    for reply, quote in (("Blue, please.", "Blue"), ("I'd like it in blue instead.", "blue")):
        s = P.named_state(B, family)
        s.apply({"requirements_complete": True, "clarification_candidates": [{"id": "q-color", "item": "1", "field": "color", "tool_name": "AskShopper", "args": {"message": "x"}, "message_path": ["message"]}]}, 1)
        task = next(w for w in s.work if w.get('kind') == 'question')
        P.observe(s, reply, name="AskShopper", args=task['args'], step=2, role={"role": "message"})
        s.apply({"requirements_complete": True, "requirements": [P.requirement(value="blue", source_id="2", quote=quote)]}, 2)
        print(family, 'V6', repr(reply), '->', s.requirements['requested-color']['value'], s.constraint_diagnostics)
    # V8 hidden requirement on a field no opened product carries (e.g. waterproof)
    s = P.named_state(B, family)
    P.observe(s, "Yes, it must be waterproof.", name="AskShopper", args={"message": "Any other requirement?"}, step=2, role={"role": "message"})
    s.apply({"requirements_complete": True, "requirements": [P.requirement(), P.requirement(id="wp", field="waterproof", value=True, source_id="2", quote="waterproof")]}, 2)
    print(family, 'V8 unbound hidden requirement: unbound=', sorted(s.unbound_requirements), 'known=', s.engine.requirements_known, 'buy=', P.buy(s), 'decline=', s.guard("Finish", {"mode": "decline"}, steps_left=12))
