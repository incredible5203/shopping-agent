import sys, json
sys.argv = ["x"]
exec(open("r15_tf5.py").read().split("ANS = [")[0])
for slot in ("S0", "S1"):
    w = World(policy=TF5, products=PRODUCTS)
    w.shopper = lambda text: "Up to 12599 PHP." if text.startswith("Budget meaning only") else "Yes."
    with MP():
        r = run(w, TF5Model(w, contract("lexicographic")), A[slot])
    print(slot, r.calls, r.blocked)
    for e in r.events[-12:]:
        print("   ", json.dumps({k: v for k, v in e.items() if k not in ("family", "implementation")})[:300])
