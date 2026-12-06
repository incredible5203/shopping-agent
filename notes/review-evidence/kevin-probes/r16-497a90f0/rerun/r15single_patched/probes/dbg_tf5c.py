import sys, json
exec(open("r15_tf5.py").read().split("ANS = [")[0])
def plain(mode):
    c = contract(mode); c.update(complete=True); c.pop("partial_reason"); c.pop("money_debts"); c["rules"]["budget"] = 12599
    c["clauses"][0] = {"quote": DEBT, "kind": "hard", "targets": ["1", "budget", "stock"]}
    return c
for mode in ("lexicographic",):
  for slot in SLOTS:
    w = World(policy=TF5, products=PRODUCTS, declared_complete=True)
    with MP():
        r = run(w, TF5Model(w, plain(mode)), A[slot])
    print("plain-budget", mode, slot, w.outcome, r.steps, r.calls, r.blocked, r.episode[-1].get("reason") if r.episode else None)
