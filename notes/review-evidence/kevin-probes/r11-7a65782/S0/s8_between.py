"""Price range 'between X PHP and Y PHP': every decode path ends with zero environment steps."""
import copy
import s2_tf5 as T
from harness import World, TF5, run, load_agent
Q = "Buy one gaming monitor priced between 10000 PHP and 12599 PHP."
agent = load_agent()
probe = agent.VerificationFSM.__new__(agent.VerificationFSM); probe.query = Q; probe.rules = {"money_unit": "PHP", "questions_limit": 4}; probe.items = {}; probe.limit = 30
debts = probe.initial_money_debts()
print("native debts:", [(d["quote"], str(d["amount"]), d["single_operand"]) for d in debts])
def contract(kind):
    c = T.contract(budget=12599)
    if kind == "partial":
        c.update(complete=False, partial_reason="monetary_relation", money_debts=[{"quote": d["quote"], "amount": int(d["amount"]), "literal_unit": "PHP", "unit": "PHP"} for d in debts])
        c["rules"]["budget"] = None
        c["clauses"] = [{"quote": Q.rstrip("."), "kind": "unresolved", "targets": ["budget"]}, {"quote": "Buy one gaming monitor", "kind": "hard", "targets": ["1"]}]
    if kind == "range_constraints":  # honest decode as two price constraints on @price
        c["rules"]["budget"] = 12599
        c["items"][0]["constraints"] = [{"id": "lo", "field": "@price", "op": "ge", "value": 10000, "unit": "PHP", "hard": True, "quote": "between 10000 PHP"}]
    c["objective"] = {"mode": "none"}
    return c
for kind in ["complete_cap", "range_constraints", "partial"]:
    w = World(policy=TF5, query=Q, products=T.PRODUCTS)
    r = run(w, T.TF5Model(w, contract(kind)), agent)
    print(f"{kind}: outcome={r.outcome} env_steps={r.steps} inference={r.inference} episode={r.episode}")
