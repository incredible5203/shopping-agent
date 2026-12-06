exec(open("r15_quote_fee.py").read().split("DESCS = [")[0])
from collections import Counter
for s in SLOTS:
    w = World(); c = tf6_contract(w); c["rules"]["requires_quote"] = True
    with MP():
        r = run(w, ScriptedModel(w, c), A[s])
    print("no quote tool, requires_quote:", s, r.steps, r.inference, dict(Counter(r.calls)), sorted(set(r.blocked)), w.outcome[:20])
