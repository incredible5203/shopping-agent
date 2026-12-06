"""exp5-shaped TF6 normal case (red only in last product) with the r11 hard red+model compile and no fallback; all four engines."""
import sys, json, copy, types, time as _t
sys.dont_write_bytecode=True
sys.path.insert(0,'/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r11-7a65782/M1')
import harness
from harness import *
from tf6_contract import tf6_contract
from pathlib import Path
pv = policy("TF6-recovery-200000.json")
COLORS = ["red", "beige", "pink", "black"]
def products(n_products, n_var):
    out = []
    for i in range(n_products):
        out.append({"product_id": f"p{i}", "title": f"Disney BL22B Bluetooth headset {i}", "brand": "Disney", "facts": {"model": "bl22b"},
                    "variants": [{"sku": f"p{i}-{c}", "price": 459.0 - i, "currency": "PHP", "in_stock": True, "options": c} for c in COLORS[:n_var]]})
    for p in out[:-1]: p["variants"] = [v for v in p["variants"] if v["options"] != "red"] or p["variants"]
    return out
R='/work/_tensor/oro/private/oro/miners/02_multi_optimizer/'; O='/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-multi/old/'
for label,path in [('M0v18',R+'agent.py'),('M0v17',O+'m0/agent.py'),('M1v16',R+'agent_v1.py'),('M1v15',O+'m1/agent_v1.py')]:
  for fb in (False, True):
    harness.AGENT=Path(path); mod=harness.load()
    c=tf6_contract(with_fallback=fb)
    def brain(purpose, ctx, req):
        if purpose == "compile": return copy.deepcopy(c)
        if purpose == "relate": return ideal_relate(ctx)
        r = ctx.get("reply"); txt = r.get("reply") if isinstance(r, dict) else r
        if ctx.get("kind") == "preference": return {"reply": {"answer": "unknown", "quote": txt}, "clarification": {"status": "no_preference", "quote": txt}, "revisions": [], "unresolved": []}
        return {"reply": {"answer": "yes", "quote": txt}, "revisions": [], "unresolved": [], "clauses": []}
    w = TFWorld(pv, products(4, 2), reply_shape="reply_only", replies=["No preference."] * 5)
    proxy, tel, hist = run(mod, w, brain)
    s = summarize(w, tel, proxy)
    print(f"{label} fallback_compiled={fb} order={[o['sku'] for o in s['orders']]} steps={len(s['calls'])} blocked={s['blocked']}", flush=True)
