import copy, sys, io, contextlib
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
with contextlib.redirect_stdout(io.StringIO()):
    import probe_new as P
B = P.load('mixed_adaptive')
s = B.LivePlan("Buy one red widget, spend at most 100 credits. Ask for approval before buying. Use at most three questions.", copy.deepcopy(P.TOOLS), 'mixed_adaptive')
s.apply(P.plan(procedures=[P.approval(applies_to='buy')]), 0)
P.observe(s, P.record(title="Red widget"), step=1)
args = {"message": "May I buy this exact cart?"}
s.apply({"requirements_complete": True, "procedure_actions": [{"identifier": "approval", "tool_name": "AskShopper", "args": args, "lines": [{"id": "a", "sku": "", "quantity": 1, "item": "1"}]}]}, 1)
P.observe(s, "Yes, go ahead and buy it.", name="AskShopper", args=args, step=2, role={"role": "message", "procedure_id": "approval"})
s.apply({"requirements_complete": True, "completed_procedures": [{"identifier": "approval", "source_id": "2", "passed": True, "quote": "Yes, go ahead"}]}, 2)
print('free-text approval completed via planner interpretation:', sorted(s.engine.completed))
print('membership after that approval:', s.decision_evidence().member(s, ('a', ''), '1'), '| buy:', P.buy(s))
