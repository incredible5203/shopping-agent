import copy, sys, io, contextlib
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
with contextlib.redirect_stdout(io.StringIO()):
    import probe_new as P
B = P.load('multi_optimizer')
tools = copy.deepcopy(P.TOOLS)
next(t for t in tools if t['function']['name'] == 'FindItems')['function']['evidence_contract'] = {"certificate_paths": [["scope"]]}
s = B.LivePlan("Buy the cheapest red widget, spend at most 100 credits. Use at most three questions.", tools, 'multi_optimizer')
p = P.plan(criteria=[{"field": "@price", "direction": "min"}], candidate_items={"a": "1", "b": "1", "c": "1", "d": "1"}, procedure_actions=[])
p['objective'] = {"kind": "unit_price", "scope": "item", "source_id": "query", "quote": "cheapest"}
s.apply(p, 0)
args = {"query": "red widget"}
ids = ["a", "b", "c", "d"]
P.observe(s, {"items": [{"id": i, "title": "Red widget"} for i in ids], "total": 4, "has_more": False,
              "scope": {"kind": "widget", "complete_scope": True, "tool": "FindItems", "args": args}}, name="FindItems", args=args, step=1)
for n, i in enumerate(ids, 2):
    P.observe(s, P.record(id=i, title="Red widget", price=80 + 5 * n), args={"id": i}, step=n)
proof = {"item": "1", "source_id": "1", "quote": "total", "authority": {"source_id": "1", "path": ["scope"]}, "total_path": ["total"], "has_more_path": ["has_more"], "seen_ids": ids}
s.apply({"requirements_complete": True, "coverage_complete": True, "coverage_evidence": proof}, 5)
print('coverage proven (certificate world):', s.coverage_proven(proof))
step = 5
for confirmed in ids:
    s.apply({"requirements_complete": True, "evidence_questions": [{"kind": "membership", "id": confirmed, "sku": "", "item": "1", "tool_name": "AskShopper", "args": {"message": "x"}, "message_path": ["message"]}]}, step)
    task = [w for w in s.work if w.get('kind') == 'question'][-1]
    step += 1
    P.observe(s, "yes", name="AskShopper", args=task['args'], step=step, role={"role": "message"})
    s.apply({"requirements_complete": True}, step)
    print(f'membership confirmed for {ids[:ids.index(confirmed)+1]} (questions used {s.questions_used}):', P.buy(s, 'a'))
