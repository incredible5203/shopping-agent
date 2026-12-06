import sys, json
exec(open("r15_tf5.py").read().split("ANS = [")[0])
for mode in ("lexicographic", "pareto"):
  for slot in SLOTS:
    w = World(policy=TF5, products=PRODUCTS, declared_complete=True)
    w.shopper = lambda text: "Up to 12599 PHP." if text.startswith("Budget meaning only") else "Yes."
    with MP():
        r = run(w, TF5Model(w, contract(mode)), A[slot])
    print(mode, slot, w.outcome, r.steps, r.calls, r.blocked, (r.episode[-1].get("stage") if r.episode else None))
