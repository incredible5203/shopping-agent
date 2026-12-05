"""S0-K7 generalization: per-variant stock/price read labelled role 'quote' under other stock-tool wordings."""
import sys
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r11-7a65782/S0")
import lib
from harness import World, tf6_contract, run
from s7_stock_as_quote import StockObserve
A = lib.agents()
DESCS = [
    "Check the CURRENT stock and price of a specific variant. Use this to verify before ordering.",  # TF6
    "Check the final price and stock of a variant before ordering.",
    "Return the total price and availability for one variant.",
    "Get a quote of current stock and price for a variant.",
    "Look up live price/stock for a SKU (final check before checkout).",
]
for slot in ("S0", "S1"):
    print("=====", slot)
    for d in DESCS:
        w = World(); c = tf6_contract(w)
        next(t for t in w.tools if t["function"]["name"] == "inspect_stock")["function"]["description"] = d
        c["tools"].append({"name": "inspect_stock", "role": "quote", "args": {}, "paths": {"id": ["product_id"], "sku": ["sku"]}})
        with lib.MP():
            r = run(w, StockObserve(w, c), A[slot])
        print(f"  {d[:70]!r:74} {r.outcome:30} steps={r.steps} stock_reads={r.calls.count('inspect_stock')} msgs={len(w.messages)}")
