exec(open("r15_quote_fee.py").read().split("DESCS = [")[0])
from collections import Counter
for s in ("S0", "S1"):
    w = QW("Get the final total for a variant, including shipping."); c = tf6_contract(w); c["rules"]["requires_quote"] = True
    c["tools"].append({"name": "get_quote", "role": "quote", "args": {}, "paths": {"id": ["product_id"], "sku": ["sku"]}})
    with MP():
        r = run(w, QM(w, c), A[s])
    print(s, r.steps, r.inference, Counter(r.calls), r.blocked[-3:], r.episode)
    w = QW("Get the final total for a variant, including shipping."); c = tf6_contract(w)
    c["tools"].append({"name": "get_quote", "role": "quote", "args": {}, "paths": {"id": ["product_id"], "sku": ["sku"]}})
    with MP():
        r = run(w, QM(w, c), A[s])
    print(s, "rq=False", r.calls, w.orders)
