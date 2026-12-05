"""Which ordinary budget phrasings compile in configure() with a truthful model contract
(complete:true, budget=N, money_unit=PHP, no clauses)?  Rejected ones need the
money-partial protocol + exact-grammar shopper restatement, or end the episode."""
from common import *
agent = load()
tools = RecordedTF6World().tools
phr = ["at or below 500 PHP", "under 500 PHP", "around 500 PHP", "about 500 PHP", "500 PHP max", "max 500 PHP",
       "with a budget of 500 PHP", "my budget is 500 PHP", "budget: 500 PHP", "500 PHP or less", "no more than 500 PHP",
       "for less than 500 PHP total", "costing 500 PHP at most", "I have 500 PHP", "up to 500 PHP", "for 500 PHP",
       "within my 500 PHP budget", "not over 500 PHP", "PHP 500 max", "₱500 max", "below PHP 500"]
for p in phr:
    q = f"I need headphones {p}, in stock."
    ep = {"environment": {"binding": {"session_id": "x"}, "policy_view": {"query": q, "tools": tools, "max_steps": 30, "finished": False}}}
    s = agent.PrecisionProofs(ep, agent.InferenceModelPolicy(), [])
    raw = {"complete": True, "coverage_complete": True,
           "items": [{"id": "1", "kind": "headphones", "quote": "headphones", "quantity": 1, "generic": False, "constraints": []}],
           "rules": {"budget": 500, "budget_strict": p.startswith(("under", "for less", "below")), "money_unit": "PHP"},
           "objective": {"mode": "none"}, "tools": [], "searches": [], "procedures": []}
    try:
        s.configure(raw)
        print(f"OK      {p!r:32s} budget={s.contract['rules'].get('budget')} strict={s.contract['rules'].get('budget_strict')}")
    except ValueError as e:
        print(f"REJECT  {p!r:32s} -> {e}  diag={ (s.compile_diagnostic or {}).get('reason') }")
