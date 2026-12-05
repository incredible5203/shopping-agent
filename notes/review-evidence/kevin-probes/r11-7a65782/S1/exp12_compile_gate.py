"""configure() hard gates that reject otherwise truthful request contracts (two attempts total)."""
from common import *
agent = load()
tools = RecordedTF6World().tools
def attempt(label, query, item_patch=None, raw_patch=None):
    ep = {"environment": {"binding": {"session_id": "x"}, "policy_view": {"query": query, "tools": tools, "max_steps": 30, "finished": False}}}
    s = agent.PrecisionProofs(ep, agent.InferenceModelPolicy(), [])
    item = {"id": "1", "kind": "gaming monitor", "quote": "gaming monitor", "quantity": 1, "generic": False, "constraints": []}
    item.update(item_patch or {})
    raw = {"complete": True, "coverage_complete": True, "items": [item],
           "rules": {"budget": 500, "budget_strict": False, "money_unit": "PHP"},
           "objective": {"mode": "none"}, "tools": [], "searches": [], "procedures": []}
    if raw_patch: raw_patch(raw)
    try:
        s.configure(raw); print(f"OK      {label}")
    except (ValueError, TypeError, KeyError, AttributeError) as e:
        print(f"REJECT  {label} -> {type(e).__name__}: {e}")
attempt("baseline", "I need a gaming monitor at most 500 PHP.")
attempt("sentence-initial capital, kind lowercased", "Gaming monitor at most 500 PHP, please.")
attempt("generic:true for 'any gaming monitor'", "Any gaming monitor at most 500 PHP.", {"generic": True})
attempt("model sets complete:false (prompt: 'uncertain means complete:false')", "I need a gaming monitor at most 500 PHP.", None, lambda r: r.update(complete=False))
attempt("objective mode none but quote missing -> fine; mode lexicographic w/o quote", "Cheapest gaming monitor at most 500 PHP.", {"kind": "gaming monitor"}, lambda r: r.update(objective={"mode": "lexicographic", "criteria": [{"field": "@price"}]}))
attempt("clauses leave the trailing '?' uncovered", "Can you find a gaming monitor at most 500 PHP?", None,
        lambda r: r.update(clauses=[{"quote": "Can you find a gaming monitor at most 500 PHP", "kind": "hard", "targets": ["1", "budget"]}]))
attempt("null optional list (conversions: null)", "I need a gaming monitor at most 500 PHP.", None, lambda r: r.update(conversions=None))
