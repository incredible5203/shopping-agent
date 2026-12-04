import sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from harness import *  # noqa
m = load('multi_optimizer')
def setup(candidate_items):
    s = m.LivePlan("Buy the cheapest red widget, spend at most 100 credits.", copy.deepcopy(TOOLS), 'multi_optimizer')
    s.apply(plan(procedures=[], procedure_actions=[], candidate_items=candidate_items, criteria=[{"field": "@price", "direction": "min"}],
                 requirements=[requirement(quote="red")]), 0)
    observe(m, s, record(id="a", title="Red widget", price=90), args={"id": "a"}, step=1)
    observe(m, s, record(id="c", title="Red widget carrying case", price=5), args={"id": "c"}, step=2)
    observe(m, s, {"results": [{"id": "a", "title": "Red widget"}, {"id": "c", "title": "Red widget carrying case"}], "total": 2, "has_more": False}, name="FindItems", args={"query": "red widget"}, step=3)
    s.apply({"requirements_complete": True, "roles": ROLES, "coverage_complete": True,
             "coverage_evidence": {"source_id": "3", "quote": "total", "total_path": ["total"], "has_more_path": ["has_more"], "seen_ids": ["a", "c"]}}, 3)
    return s
s = setup({})
print('default scope: buy widget a ->', s.guard("Finish", {"mode": "buy", "id": "a", "quantity": 1}, steps_left=8))
print('default scope: buy case c   ->', s.guard("Finish", {"mode": "buy", "id": "c", "quantity": 1}, steps_left=8))
s = setup({"a": "1", "c": "not-requested"})
print('planner maps c away, no evidence: buy a ->', s.guard("Finish", {"mode": "buy", "id": "a", "quantity": 1}, steps_left=8))
